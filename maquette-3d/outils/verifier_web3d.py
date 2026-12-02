import json, struct, os

def inspect_glb(path):
    with open(path, 'rb') as f:
        magic = f.read(4)
        version, length = struct.unpack('<II', f.read(8))
        chunk_len, chunk_type = struct.unpack('<II', f.read(8))
        json_data = json.loads(f.read(chunk_len).decode('utf-8'))
        materials = json_data.get('materials', [])
        nodes = json_data.get('nodes', [])
        meshes = json_data.get('meshes', [])
        print(f"=== {path} (size: {os.path.getsize(path):,} octets) ===")
        print(f"  Nodes: {len(nodes)}, Meshes: {len(meshes)}, Materials: {len(materials)}")
        for m in materials:
            pbr = m.get('pbrMetallicRoughness', {})
            color = pbr.get('baseColorFactor')
            name = m.get('name')
            print(f"    * Material: {name:20s} baseColor={color} rough={pbr.get('roughnessFactor')} metal={pbr.get('metallicFactor')}")

for p in ['maquette-3d/blender/ecuries.glb', 'maquette-3d/blender/chapelle.glb', 'maquette-3d/blender/basse-cour.glb']:
    inspect_glb(p)
