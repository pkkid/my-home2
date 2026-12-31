// Makes sounds next to the picture, because some of them take longer than a frame.
import { make, type Made } from './noises';

self.onmessage = ({ data: { names, rate } }: MessageEvent<{ names: Made[]; rate: number }>) => {
  for (const name of names) {
    const a = make(name, rate);
    (self as unknown as Worker).postMessage({ name, a }, [a.buffer]);
  }
};
