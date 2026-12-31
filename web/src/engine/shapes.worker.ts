// Fetches and unpacks shapes beside the picture: rooms as ordinary glTF files, plants as lists of numbers.
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { bytes } from './files';
import { glb, isShapes, unpack } from './meshcodec';
import { unpackPlant } from './plantcodec';

const answer = (m: unknown, give: Transferable[] = []) => (self as unknown as Worker).postMessage(m, give);
self.onmessage = async ({ data: { id, url, plant } }: MessageEvent) => {
  try {
    const raw = await bytes(url);
    await MeshoptDecoder.ready;
    const index = (to: Uint8Array, count: number, size: number, from: Uint8Array) =>
      MeshoptDecoder.decodeIndexBuffer(to, count, size, from);
    if (plant) {
      const lists = unpackPlant(new Uint8Array(raw), index);
      answer({ id, got: lists }, [...new Set(Object.values(lists).map(a => a.data.buffer as ArrayBuffer))]);
      return;
    }
    let got = raw;
    if (isShapes(new Uint8Array(raw))) {
      const { head, surfaces } = unpack(new Uint8Array(raw), index);
      got = glb(head, surfaces);
    }
    answer({ id, got }, [got]); // the two older scenes may still hold an ordinary glTF
  } catch (e) {
    answer({ id, error: String((e as Error)?.message ?? e) });
  }
};
