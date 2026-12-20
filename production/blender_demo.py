"""Original low-poly demonstration scene: Three Knocks, a miniature signal receiver."""
import math

import bpy
from mathutils import Vector

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
scene = bpy.context.scene
scene.render.engine = "BLENDER_WORKBENCH"
scene.render.resolution_x, scene.render.resolution_y = 640, 360
scene.render.resolution_percentage = 100
scene.render.fps = 12
scene.frame_start, scene.frame_end = 1, 48
scene.view_settings.view_transform = "Standard"
shading = scene.display.shading
shading.light = "STUDIO"
shading.studiolight_rotate_z = .65
shading.color_type = "MATERIAL"
shading.show_shadows = True
shading.show_cavity = True
shading.cavity_type = "BOTH"
shading.curvature_ridge_factor = 1.25
shading.curvature_valley_factor = 1.02
shading.cavity_ridge_factor = 1.2
shading.cavity_valley_factor = .95
shading.show_object_outline = False
shading.background_type = "WORLD"
scene.world.color = (.046, .073, .091)
scene.world.use_nodes = True
scene.world.node_tree.nodes.get("Background").inputs[0].default_value = (.09, .135, .16, 1)

def color(name, hexcode, metal=0):
    rgb = tuple(((int(hexcode[i:i+2], 16) / 255 + .055) / 1.055) ** 2.4 for i in (0, 2, 4))
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*rgb, 1)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1)
    bsdf.inputs["Roughness"].default_value = .42
    bsdf.inputs["Metallic"].default_value = metal
    return mat

ink = color("Receiver enamel", "1B3546")
floor = color("Deep teal workbench", "253843")
brass = color("Brass edging", "C18861", .32)
tan = color("Ceramic ivory", "F9D5A0")
sage = color("Signal mint", "68B2A2")
dim = color("Speaker graphite", "111D28")
disc = color("Speaker face", "315869")
leg = color("Receiver walnut", "825148")
hot = color("Signal amber", "EC784D")
dark = color("Sleeping indicator", "52362F")

def put(obj, name, mat):
    obj.name = name
    obj.data.materials.append(mat)
    return obj

def bevel(o, width, n=3):
    if width:
        m = o.modifiers.new("Soft edge", "BEVEL")
        m.width, m.segments = width, n
        o.modifiers.new("Clean normals", "WEIGHTED_NORMAL")
    return o

def cube(name, loc, dims, mat, round=.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = put(bpy.context.object, name, mat)
    o.dimensions = dims
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return bevel(o, round)

def cyl(name, loc, radius, depth, mat, front=False, edge=.02):
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=radius, depth=depth,
        location=loc, rotation=(math.pi/2 if front else 0, 0, 0))
    return bevel(put(bpy.context.object, name, mat), edge)

def ring(name, loc, radius, mat, front=False):
    bpy.ops.mesh.primitive_torus_add(major_segments=40, minor_segments=8, major_radius=radius,
        minor_radius=.014, location=loc, rotation=(math.pi/2 if front else 0, 0, 0))
    return put(bpy.context.object, name, mat)


cube("Seamless tabletop", (0, 0, -.22), (200, 200, .38), floor)
cube("Beveled floating presentation pedestal", (0, 0, .16), (5.65, 3.02, .34), leg, .15)
cube("Thin brass plinth", (0, 0, .34), (5.51, 2.91, .06), brass, .025)
cube("Receiver main housing", (0, 0, 1.18), (4.82, 1.86, 1.58), ink, .16)
cube("Receiver warm metallic front", (0, -.911, 1.18), (4.64, .17, 1.41), brass, .08)
cube("Receiver face inset", (0, -1.001, 1.18), (4.45, .085, 1.22), ink, .07)
for x in (-1.7, 1.7):
    for y in (-.56, .56):
        cyl("Vibration-damping foot", (x, y, .415), .16, .16, dim)
cyl("Round speaker outer bezel", (-1.29, -1.065, 1.19), .526, .11, dim, True)
cyl("Recessed speaker cone", (-1.29, -1.124, 1.19), .443, .07, disc, True)
for idx, radius in enumerate((.43, .36, .3, .235, .172)):
    ring(f"Engraved speaker groove {idx}", (-1.29, -1.166, 1.19), radius, dim, True)
cyl("Speaker center", (-1.29, -1.179, 1.19), .123, .025, brass, True)
cube("Signal display recess", (.62, -1.065, 1.399), (2.16, .047, .45), dim, .062)
for k in range(15):
    x = -.3 + k * .13
    for y in range(2):
        cube("Signal display calibration tick", (x, -1.093, 1.282 + y*.243), (.025, .019, .018), sage, .003)
bars = []
for k in range(11):
    x = -.21 + k *.168
    o = cube("Signal band", (x, -1.104, 1.399), (.07, .035, .137), sage, .015)
    bars.append(o)
for i, x in enumerate((.22, .80, 1.38)):
    cyl("Brass selector mount", (x, -1.07, .837), .139, .075, dim, True)
    cyl("Circular tuning knob", (x, -1.145, .837), .103, .1, brass if i else tan, True)
    o = cube("Tuning mark", (x, -1.2, .875), (.019, .022, .058), dim, .005)

cube("Antenna socket", (1.82, .54, 1.993), (.24, .25, .085), dim, .024)
mast = cyl("Telescoping antenna", (1.973, .54, 2.42), .033, .93, brass)
mast.rotation_euler[1] = .338
bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=.074, location=(2.123, .54, 2.854))
put(bpy.context.object, "Rounded antenna tip", tan)
cyl("Status LED bezel", (1.946, -1.048, .914), .073, .046, dim, True)
led = cyl("Warm status indicator", (1.946, -1.078, .914), .046, .035, hot, True)

world_rings = []
for i in range(3):
    r = ring(f"Three knocks - ripple {i}", (0, 0, 2.18 + i*.18), 2.71, hot if i==0 else brass)
    world_rings.append(r)
    for f, scale in [(1, 0), (26+i*2, 0), (28+i*2, .43), (34+i*2, 1.0), (43+i, 1.19), (45+i, 0.0)]:
        r.scale = (scale, scale, scale)
        r.keyframe_insert(data_path="scale", frame=f)

for k, o in enumerate(bars):
    for f in range(1,49):
        noise = (.24 + .58 * abs(math.sin(f*.31+k*1.1))) * (1 if f>24 else .36)
        event = max(max(0, 1-abs(f - q) / 2.0) for q in (26,28,32))
        o.scale.z = .16 + noise + event * 1.18 * (1-abs(k-5)/13)
        o.keyframe_insert(data_path="scale", index=2, frame=f)
for f, s in ((1,.7),(25,.7),(26,1.13),(27,.7),(28,1.13),(29,.7),(32,1.12),(34,.8),(48,.82)):
    led.scale = (s,s,s)
    led.keyframe_insert(data_path="scale", frame=f)

def light(name, loc, points_to, energy, size, rgb):
    d = bpy.data.lights.new(name, "AREA")
    d.energy, d.shape, d.size, d.color = energy, "DISK", size, rgb
    obj = bpy.data.objects.new(name, d)
    scene.collection.objects.link(obj)
    obj.location = loc
    obj.rotation_euler = (Vector(points_to)-obj.location).to_track_quat("-Z","Y").to_euler()
light("Warm softbox", (-3,-4,7), (0,0,1), 850, 5, (1,.78,.59))
light("Cool rim softbox", (4,4,5), (0,0,1), 650, 4, (.46,.71,1))

def aim(camera, target):
    camera.rotation_euler = (Vector(target) - camera.location).to_track_quat("-Z","Y").to_euler()
bpy.ops.object.camera_add()
cam = bpy.context.object
cam.data.type = "ORTHO"
scene.camera = cam
for frame, loc, target, scale in (
        (1, (7.7,-10.5,6.0), (0,0,1.44), 9.6),
        (20, (4.4,-10.7,4.76), (0,0,1.38), 8.05),
        (31, (2.5,-10.2,4.30), (0,0,1.42), 7.68),
        (48, (-.95,-10.5,3.56), (.01,0,1.41), 8.1)):
    cam.location = loc
    aim(cam, target)
    cam.data.ortho_scale = scale
    cam.keyframe_insert(data_path="location", frame=frame)
    cam.keyframe_insert(data_path="rotation_euler", frame=frame)
    cam.data.keyframe_insert(data_path="ortho_scale", frame=frame)
scene.frame_set(1)
