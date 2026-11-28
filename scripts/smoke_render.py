"""Render a generated cube offscreen and verify the saved camera PNG."""

import argparse
from contextlib import contextmanager
from pathlib import Path
import sys
from time import monotonic
import traceback


WIDTH, HEIGHT = 320, 240


@contextmanager
def camera_scene():
    import omni.replicator.core as rep
    import omni.timeline
    import omni.usd
    from pxr import Gf, Sdf, UsdGeom, UsdLux, UsdShade

    context = omni.usd.get_context()
    context.new_stage()
    stage = context.get_stage()
    UsdGeom.SetStageUpAxis(stage, UsdGeom.Tokens.y)

    cube = UsdGeom.Cube.Define(stage, "/World/Cube")
    cube.CreateSizeAttr(1.0)
    cube.AddRotateXYZOp().Set(Gf.Vec3f(25, 35, 0))
    material = UsdShade.Material.Define(stage, "/World/Red")
    shader = UsdShade.Shader.Define(stage, "/World/Red/Surface")
    shader.CreateIdAttr("UsdPreviewSurface")
    diffuse = shader.CreateInput("diffuseColor", Sdf.ValueTypeNames.Color3f)
    emissive = shader.CreateInput("emissiveColor", Sdf.ValueTypeNames.Color3f)

    def set_blue(blue):
        diffuse.Set(Gf.Vec3f(0.01, 0.01, 0.7) if blue else Gf.Vec3f(0.7, 0.01, 0.01))
        emissive.Set(Gf.Vec3f(0.01, 0.01, 0.4) if blue else Gf.Vec3f(0.4, 0.01, 0.01))

    set_blue(False)
    material.CreateSurfaceOutput().ConnectToSource(shader.ConnectableAPI(), "surface")
    UsdShade.MaterialBindingAPI.Apply(cube.GetPrim()).Bind(material)
    light = UsdLux.DomeLight.Define(stage, "/World/Light")
    light.CreateIntensityAttr(300)

    camera = UsdGeom.Camera.Define(stage, "/World/Camera")
    camera.AddTranslateOp().Set(Gf.Vec3d(0, 0, 4))
    camera.CreateFocalLengthAttr(35)

    product = rep.create.render_product(str(camera.GetPath()), (WIDTH, HEIGHT))
    rgb = rep.AnnotatorRegistry.get_annotator("rgb")
    rgb.attach([product])
    timeline = omni.timeline.get_timeline_interface()
    try:
        timeline.play()
        yield rgb, set_blue
    finally:
        timeline.stop()
        rgb.detach([product])
        product.destroy()


def capture_frame(app, rgb, *, blue=False, stable_frames=1):
    import numpy as np

    last_frame = None
    matching_frames = 0
    deadline = monotonic() + 40
    while monotonic() < deadline:
        app.update()
        frame = np.asarray(rgb.get_data())
        if frame.shape not in ((HEIGHT, WIDTH, 3), (HEIGHT, WIDTH, 4)):
            matching_frames = 0
            continue
        if frame.dtype != np.uint8:
            raise RuntimeError(f"Unexpected camera buffer dtype {frame.dtype}")
        last_frame = frame[:, :, :3].copy()
        if cube_center_is_visible(last_frame[:, :, ::-1] if blue else last_frame):
            matching_frames += 1
            if matching_frames >= stable_frames:
                return last_frame
        else:
            matching_frames = 0
    if last_frame is None:
        raise RuntimeError("No RGB frame of the expected size within 40 s")
    if stable_frames > 1:
        raise RuntimeError("The expected cube color did not stabilize within 40 s")
    return last_frame


def render_cube(app, output):
    from PIL import Image

    print("Waiting for RGB from /World/Camera", flush=True)
    with camera_scene() as (rgb, _):
        frame = capture_frame(app, rgb)
    # Keep a diagnostic frame even when verification will reject its pixels.
    with output.open("xb") as png:
        Image.fromarray(frame).save(png, format="PNG")


def red_cube_mask(pixels):
    red, green, blue = pixels.astype("int16").transpose(2, 0, 1)
    return (red > 40) & (red - green > 25) & (red - blue > 25)


def cube_center_is_visible(pixels):
    center = pixels[HEIGHT // 2 - 10 : HEIGHT // 2 + 10, WIDTH // 2 - 10 : WIDTH // 2 + 10]
    return red_cube_mask(center).mean() >= 0.5


def verify_png(output):
    import numpy as np
    from PIL import Image

    with Image.open(output) as saved:
        if saved.format != "PNG" or saved.size != (WIDTH, HEIGHT):
            raise RuntimeError("Saved camera image has an unexpected format or size")
        pixels = np.asarray(saved.convert("RGB"))

    nonblack = np.count_nonzero(np.any(pixels > 0, axis=2))
    cube_pixels = np.count_nonzero(red_cube_mask(pixels))
    print(
        f"Saved {output}: {WIDTH}x{HEIGHT}, nonblack={nonblack}/{WIDTH * HEIGHT}, "
        f"red cube pixels={cube_pixels}",
        flush=True,
    )
    if nonblack == 0 or not cube_center_is_visible(pixels):
        raise RuntimeError("Camera PNG did not show the expected red cube")


def create_app():
    from isaacsim import SimulationApp

    return SimulationApp(
        {
            "headless": True,
            "hide_ui": True,
            "extra_args": ["--/rtx/hydra/supportMultiTickRate=false"],
        }
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="Destination PNG")
    parser.add_argument("--verify-only", action="store_true", help="Verify an existing PNG")
    args = parser.parse_args()
    if args.verify_only:
        verify_png(args.output)
        return
    if args.output.exists():
        parser.error(f"destination already exists: {args.output}")

    # SimulationApp forwards the remaining process arguments to Kit.
    del sys.argv[1:]
    app = create_app()
    exit_code = 1
    try:
        render_cube(app, args.output)
        verify_png(args.output)
        print("Headless camera smoke test passed", flush=True)
        exit_code = 0
    except Exception:
        traceback.print_exc()
    finally:
        app.close(exit_code=exit_code)
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
