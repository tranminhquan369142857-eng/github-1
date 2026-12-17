# Fly Away Cottage — Blender procedural modeling starter
# Run in Blender 3.6+ / 4.x: Scripting workspace > New > paste > Run Script.
# Creates editable mesh objects, materials, collections, camera, and lights.
import bpy, math
from mathutils import Vector

# Clean scene
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
for datablocks in (bpy.data.collections,):
    pass
for c in list(bpy.data.collections):
    if c.name != "Collection":
        bpy.data.collections.remove(c)
root = bpy.context.scene.collection
for c in list(root.children):
    root.children.unlink(c)
def collection(name):
    c=bpy.data.collections.new(name); root.children.link(c); return c
COL={}
for n in ["01_HULL","02_COTTAGE","03_GARDEN","04_SAILS_RIGGING","05_FLIGHT_SYSTEM","06_DETAILS","07_STAGE"]:
    COL[n]=collection(n)

def mat(name, color, metallic=0.0, rough=0.55):
    m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True
    bs=m.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value=(*color,1)
    bs.inputs["Metallic"].default_value=metallic
    bs.inputs["Roughness"].default_value=rough
    return m
wood=mat("Warm walnut wood",(0.22,.105,.045))
wood2=mat("Honey oak",(0.48,.27,.11))
trim=mat("Golden brass",(.62,.39,.12),.72,.28)
plaster=mat("Warm cottage plaster",(.78,.68,.49))
roof=mat("Slate blue roof",(.12,.20,.28),.18)
glass=mat("Blue window glass",(.12,.39,.52),.25,.2)
cloth=mat("Ivory sailcloth",(.91,.85,.70),0,.8)
leaf=mat("Garden foliage",(.08,.28,.12))
flower=mat("Lavender flowers",(.55,.30,.68))
pink=mat("Rose flowers",(.85,.35,.48))
metal=mat("Engine iron",(.12,.15,.18),.8,.3)
crystal=mat("Aether crystal",(.08,.65,.82),.25,.18)

def link_obj(obj, col):
    for c in list(obj.users_collection): c.objects.unlink(obj)
    col.objects.link(obj); return obj
def bevel(obj, amount=.08, segments=3):
    mod=obj.modifiers.new("Soft crafted edges","BEVEL"); mod.width=amount; mod.segments=segments
    obj.modifiers.new("Weighted corner normals","WEIGHTED_NORMAL")
    return obj
def cube(name, loc, scale, material, col, bev=.04):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o=bpy.context.object; o.name=name; o.dimensions=scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.data.materials.append(material); link_obj(o,col)
    if bev: bevel(o,bev)
    return o
def cyl(name, loc, radius, depth, material, col, vertices=24, rot=None):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=loc)
    o=bpy.context.object; o.name=name; o.data.materials.append(material); link_obj(o,col)
    if rot: o.rotation_euler=rot
    bevel(o,.025,2); return o
def uv(name, loc, scale, material, col):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, location=loc)
    o=bpy.context.object; o.name=name; o.scale=scale; o.data.materials.append(material); link_obj(o,col)
    bpy.ops.object.shade_smooth(); return o
def beam(name,a,b,r,material,col,vertices=12):
    a,b=Vector(a),Vector(b); d=b-a
    o=cyl(name,(a+b)/2,r,d.length,material,col,vertices)
    o.rotation_mode='QUATERNION'; o.rotation_quaternion=d.to_track_quat('Z','Y')
    return o
def mesh_obj(name, verts, faces, material, col, smooth=False):
    me=bpy.data.meshes.new(name+"Mesh"); me.from_pydata(verts,[],faces); me.materials.append(material); me.update()
    o=bpy.data.objects.new(name,me); col.objects.link(o)
    if smooth:
        for p in me.polygons:p.use_smooth=True
    return o

# Sculpted-looking hull: lofted cross sections along the length (actual mesh topology)
sections=[(-6.0,.18,.0),(-5.2,.85,.72),(-3.8,1.15,1.0),(0,1.25,1.08),(3.8,1.12,.92),(5.2,.78,.65),(6.0,.10,.10)]
verts=[]
for x,w,h in sections:
    verts += [(x,-.48,-w),(x,.15,-w*.88),(x,.72,-w*.58),(x,.72,w*.58),(x,.15,w*.88),(x,-.48,w)]
faces=[]
ring=6
for i in range(len(sections)-1):
    for j in range(ring):
        a=i*ring+j; b=i*ring+(j+1)%ring
        faces.append((a,b,b+ring,a+ring))
faces += [tuple(range(ring-1,-1,-1)),tuple((len(sections)-1)*ring+j for j in range(ring))]
hull=mesh_obj("HULL | lofted wooden ship body",verts,faces,wood,COL["01_HULL"])
bevel(hull,.06,2)
# upper deck
cube("Main deck", (0,.15,0),(8.7,.24,2.55),wood2,COL["01_HULL"],.10)
# lower keel spine
beam("Keel spine",( -4,-.72,0),(4,-.72,0),.13,trim,COL["01_HULL"])

# Cottage main volume and two wings
cube("Central cottage volume",(.15,1.18,0),(4.5,1.75,2.15),plaster,COL["02_COTTAGE"],.08)
cube("Forward cabin",(-2.55,.95,0),(1.65,1.25,1.95),plaster,COL["02_COTTAGE"],.06)
cube("Aft cabin",(2.85,.95,0),(1.55,1.30,1.95),plaster,COL["02_COTTAGE"],.06)
# roof gables, custom triangular prism
def gable_roof(name,x1,x2,y0,ypeak,zwidth,material):
    v=[(x1,y0,-zwidth),(x2,y0,-zwidth),((x1+x2)/2,ypeak,-zwidth),
       (x1,y0,zwidth),(x2,y0,zwidth),((x1+x2)/2,ypeak,zwidth)]
    f=[(0,1,2),(3,5,4),(0,3,4,1),(0,2,5,3),(1,4,5,2)]
    o=mesh_obj(name,v,f,material,COL["02_COTTAGE"]); bevel(o,.045,2); return o
gable_roof("Main slate gable roof",-2.25,2.55,2.05,2.9,1.2,roof)
gable_roof("Fore cabin roof",-3.45,-1.65,1.55,2.15,1.12,wood2)
gable_roof("Aft cabin roof",2.05,3.65,1.58,2.18,1.08,roof)

# Repeated framed windows on both sides
for side in [-1,1]:
    z=side*1.09
    for i,x in enumerate([-1.35,-.35,.65,1.65]):
        cube(f"Window frame {side} {i}",(x,1.22,z),( .62,.82,.10),trim,COL["06_DETAILS"],.035)
        cube(f"Window glass {side} {i}",(x,1.22,z+side*.058),(.49,.68,.035),glass,COL["06_DETAILS"],.015)
        cube(f"Window mullion {side} {i}",(x,1.22,z+side*.085),(.045,.68,.025),wood,COL["06_DETAILS"],.008)
    for i,x in enumerate([-2.9,-2.25,2.55,3.15]):
        cube(f"Cabin window {side} {i}",(x,.98,side*1.0),(.40,.57,.08),glass,COL["06_DETAILS"],.025)

# Walkway balcony and railings
cube("Port balcony",(.1,.53,-1.55),(5.6,.12,.72),wood2,COL["02_COTTAGE"],.04)
cube("Starboard balcony",(.1,.53,1.55),(5.6,.12,.72),wood2,COL["02_COTTAGE"],.04)
for side in [-1,1]:
    z=side*1.87
    beam("Balcony top rail A",(-2.7,.95,z),(2.9,.95,z),.045,trim,COL["06_DETAILS"])
    for x in [i*.32-2.6 for i in range(18)]:
        beam("Baluster",(x,.58,z),(x,.94,z),.025,wood,COL["06_DETAILS"])

# Garden planters, stems, leaves and flower clusters
for i in range(15):
    x=-3.0+i*.43; z=-1.58 if i%2==0 else 1.58
    cube(f"Planter {i}",(x,.68,z),(.34,.28,.34),wood2,COL["03_GARDEN"],.045)
    for j in range(3):
        dx=(j-1)*.09
        beam("Flower stem",(x+dx,.80,z),(x+dx,.99+(j%2)*.12,z),.018,leaf,COL["03_GARDEN"])
        uv("Flower head",(x+dx,.99+(j%2)*.12,z),(.10,.075,.10),pink if (i+j)%2 else flower,COL["03_GARDEN"])
# garden pergola
for x in [-2.8,2.8]:
    for z in [-1.25,1.25]: beam("Pergola post",(x,.65,z),(x,2.25,z),.055,wood2,COL["03_GARDEN"])
for z in [-1.25,1.25]: beam("Pergola beam",(-2.8,2.25,z),(2.8,2.25,z),.06,wood2,COL["03_GARDEN"])
for x in [-2.8,-1.4,0,1.4,2.8]: beam("Pergola crossbar",(x,2.25,-1.25),(x,2.25,1.25),.04,wood2,COL["03_GARDEN"])

# Mast and curved sail panels (mesh surface with a subtle belly)
for mi,x in enumerate([-2.8,.15,2.75]):
    beam("Mast", (x,.3,0),(x,6.0,0),.075,wood,COL["04_SAILS_RIGGING"])
    beam("Yardarm",(x-1.45,4.65,0),(x+1.45,4.65,0),.055,trim,COL["04_SAILS_RIGGING"])
    v=[]
    for row in range(5):
        t=row/4
        for col in range(7):
            u=col/6
            xx=x+(u-.5)*2.7*(1-.16*t)
            yy=4.55-2.0*t + .20*math.sin(math.pi*u)*math.sin(math.pi*t)
            zz=-.12 + .22*math.sin(math.pi*u)
            v.append((xx,yy,zz))
    f=[]
    for r in range(4):
        for cc in range(6):
            a=r*7+cc;f.append((a,a+1,a+8,a+7))
    sail=mesh_obj(f"Sail {mi+1} | curved cloth",v,f,cloth,COL["04_SAILS_RIGGING"],True)
    sol=sail.modifiers.new("Cloth thickness","SOLIDIFY");sol.thickness=.018
    for xx in [-1.2,0,1.2]:
        beam("Rigging line",(x+xx,.4,0),(x,5.9,0),.012,trim,COL["04_SAILS_RIGGING"])

# Aft engine nacelle and propeller (stern at +X)
cyl("Engine housing",(5.65,.25,0),.48,1.35,metal,COL["05_FLIGHT_SYSTEM"],32,(0,math.pi/2,0))
cyl("Propeller hub",(6.45,.25,0),.22,.45,trim,COL["05_FLIGHT_SYSTEM"],24,(0,math.pi/2,0))
for a in range(4):
    ang=a*math.pi/2
    p1=(6.55,.25+math.cos(ang)*.20,math.sin(ang)*.20)
    p2=(6.55,.25+math.cos(ang)*1.28,math.sin(ang)*1.28)
    beam("Propeller blade",p1,p2,.14,metal,COL["05_FLIGHT_SYSTEM"],16)
# side auxiliary fins
for side in [-1,1]:
    beam("Side stabilizer",(3.8,.1,side*.8),(5.8,.1,side*2.0),.10,trim,COL["05_FLIGHT_SYSTEM"])
# hanging aether crystals
for x in [-4.3,0,4.3]:
    beam("Crystal chain",(x,-.4,-.85),(x,-1.05,-.85),.025,trim,COL["05_FLIGHT_SYSTEM"])
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=.25,location=(x,-1.28,-.85))
    o=bpy.context.object;o.name="Aether crystal";o.scale=(.65,1.5,.65);o.data.materials.append(crystal);link_obj(o,COL["05_FLIGHT_SYSTEM"])

# Decorative portholes along hull
for x in [-4.5,-3.5,-2.5,2.5,3.5,4.5]:
    for side in [-1,1]:
        cyl("Brass porthole",(x,-.02,side*1.04),.13,.07,trim,COL["06_DETAILS"],24,(math.pi/2,0,0))

# Stage ground, camera, lighting
ground=mat("Sky backdrop",(0.42,.68,.86))
cube("Display plinth",(0,-2.0,0),(16,.12,8),ground,COL["07_STAGE"],.15)
def point_at(obj, target): obj.rotation_euler=(Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add(location=(13,10,15))
cam=bpy.context.object;cam.name="Presentation Camera";point_at(cam,(0,1,0));cam.data.lens=48
link_obj(cam,COL["07_STAGE"]);bpy.context.scene.camera=cam
for name,loc,power,size in [("Key", (2,10,8),1800,8),("Fill",(-8,5,-5),1100,7),("Rim",(4,7,-8),1400,6)]:
    bpy.ops.object.light_add(type='AREA',location=loc);l=bpy.context.object;l.name=name;l.data.energy=power;l.data.shape='DISK';l.data.size=size;point_at(l,(0,1,0));link_obj(l,COL["07_STAGE"])
scene=bpy.context.scene
scene.render.engine='BLENDER_EEVEE_NEXT' if hasattr(scene, "eevee") else 'BLENDER_EEVEE'
scene.render.resolution_x=1400;scene.render.resolution_y=1000;scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
scene.world.color=(.18,.24,.32)
# Set a useful viewport angle
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        area.spaces.active.region_3d.view_distance=19
        area.spaces.active.region_3d.view_location=(0,1,0)
# Select hull and save
bpy.ops.object.select_all(action='DESELECT')
hull.select_set(True);bpy.context.view_layer.objects.active=hull
print("Fly Away Cottage scene created. Save as .blend and inspect the editable mesh objects.")
