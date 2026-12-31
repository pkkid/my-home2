"""Sky, sun, and lamps for one scene.json. Light units: 1 unit is about 13,500 lux."""
import math
import bpy
from mathutils import Matrix, Vector
from .common import ROOT, material_spec, srgb

LUX_PER_UNIT = 13500


def sun_direction(t):
    d = Vector(material_spec(t["sky"])["sun"]["direction"])
    return (Matrix.Rotation(math.radians(t["yaw"]), 3, "Z") @ d).normalized()


class Lights:
    def __init__(self, cfg):
        self.cfg = cfg
        w = bpy.data.worlds.new("sky"); bpy.context.scene.world = w; w.use_nodes = True
        nt = w.node_tree; nt.nodes.clear()
        self.bg = nt.nodes.new("ShaderNodeBackground"); out = nt.nodes.new("ShaderNodeOutputWorld")
        self.env, self.map, co = nt.nodes.new("ShaderNodeTexEnvironment"), nt.nodes.new("ShaderNodeMapping"), nt.nodes.new("ShaderNodeTexCoord")
        nt.links.new(co.outputs["Generated"], self.map.inputs[0]); nt.links.new(self.map.outputs[0], self.env.inputs[0])
        nt.links.new(self.env.outputs[0], self.bg.inputs[0]); nt.links.new(self.bg.outputs[0], out.inputs[0])
        s = bpy.data.lights.new("sun", "SUN"); s.angle = math.radians(0.53)
        # Baking everything at once (bl/live.py): the sun that falls straight onto a surface is live in the browser, so it only counts from the first bounce on.
        s.use_nodes = True; nt = s.node_tree; e = nt.nodes["Emission"]; path = nt.nodes.new("ShaderNodeLightPath"); self.later = nt.nodes.new("ShaderNodeMath"); self.later.operation = "GREATER_THAN"; self.later.inputs[1].default_value = 1.5; nt.links.new(path.outputs["Ray Depth"], self.later.inputs[0]); self.emit = e
        self.sun = bpy.data.objects.new("sun", s); bpy.context.scene.collection.objects.link(self.sun)
        self.area = {name: sum(p.area for o in bpy.data.objects if o.get("lamp") == name for p in o.data.polygons) for name in cfg["lamps"]}      # now, because a screen that is part of a room is joined with it later
        self.glow = {name: self.wire([o for o in bpy.data.objects if o.get("lamp") == name]) for name in cfg["lamps"]}
        self.off()

    def wire(self, obs):
        """Gives one lamp its own copies of its materials, so lamps with the same bulbs switch separately."""
        nodes, copies = [], {}
        for o in obs:
            if o.data.users > 1: o.data = o.data.copy()
            for i, m in enumerate(o.data.materials):
                if m.name not in copies:
                    c = copies[m.name] = m.copy(); nt = c.node_tree; n = nt.nodes.get("EMIT")
                    if not n:              # a screen: whatever it is made of, plus light
                        n, both, out = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeAddShader"), next(x for x in nt.nodes if x.type == "OUTPUT_MATERIAL")
                        nt.links.new(out.inputs[0].links[0].from_socket, both.inputs[0]); nt.links.new(n.outputs[0], both.inputs[1]); nt.links.new(both.outputs[0], out.inputs[0])
                    nodes.append(n)
                o.data.materials[i] = copies[m.name]
        return nodes

    def off(self):
        self.bg.inputs[1].default_value = 0
        self.sun.data.energy = 0; self.sun.hide_render = True
        for lamp in self.cfg["lamps"]:
            self.lamp(lamp, 0)

    def sky(self, time, scale=1.0, file="sky-nosun.hdr"):
        t = self.cfg["times"][time]
        self.env.image = bpy.data.images.load(str(ROOT / "materials" / t["sky"] / file), check_existing=True)
        self.map.inputs["Rotation"].default_value = (0, 0, -math.radians(t["yaw"]))
        self.bg.inputs[1].default_value = t["scale"] * scale

    def sunlight(self, time, scale=1.0, bounced=False):
        t = self.cfg["times"][time]
        e = material_spec(t["sky"])["sun"]["irradiance"]; m = max(e)
        self.sun.hide_render = False; nt = self.sun.data.node_tree
        for l in list(self.emit.inputs["Strength"].links): nt.links.remove(l)
        if bounced: nt.links.new(self.later.outputs[0], self.emit.inputs["Strength"])
        self.sun.data.energy = m * t["scale"] * scale
        self.sun.data.color = [c / m for c in e]
        self.sun.rotation_euler = sun_direction(t).to_track_quat("Z", "Y").to_euler()

    def lamp(self, name, dim=1.0, tint=False):
        """A diffuse emitter of area A and flux F has radiance F / (pi A)."""
        spec = self.cfg["lamps"][name]
        area = self.area[name]
        color = srgb(spec["color"]) if tint else (1, 1, 1)
        lum = 0.2126 * color[0] + 0.7152 * color[1] + 0.0722 * color[2]
        for n in self.glow[name]:
            n.inputs["Color"].default_value = (*[c / lum for c in color], 1)
            n.inputs["Strength"].default_value = dim * spec["lumens"] / LUX_PER_UNIT / (math.pi * area) if area else 0
