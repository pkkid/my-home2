// Builds search trees next to the picture, so that a room that arrives does not stop it.
import { BufferAttribute, BufferGeometry } from 'three/webgpu';
import { MeshBVH } from 'three-mesh-bvh';

self.onmessage = ({ data: { id, points, index } }: MessageEvent) => {
  const g = new BufferGeometry();
  g.setAttribute('position', new BufferAttribute(points, 3));
  g.setIndex(new BufferAttribute(index, 1));
  const { roots } = MeshBVH.serialize(new MeshBVH(g, { maxDepth: 80 }), { cloneBuffers: false }) as unknown as {
    roots: ArrayBuffer[];
  };
  (self as unknown as Worker).postMessage({ id, points, index, roots }, [points.buffer, index.buffer, ...roots]);
};
