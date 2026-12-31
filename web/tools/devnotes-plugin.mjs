// Development only: takes notes from the game (F1), saves them, and passes them to T3 Code.
import { join } from 'node:path';
import { ROOT, save, send } from './devnotes.mjs';

const server = {
  name: 'devnotes',
  apply: 'serve',
  configureServer(vite) {
    // Vite does not follow generated files, so a rebuilt house or scene would not show. These are written last.
    // Only for `pnpm dev`: the automatic tests start their own server, and a rebuild must not reload their page halfway.
    const built = process.env.DEVNOTES_BUILT
      ? [process.env.DEVNOTES_BUILT]
      : vite.config.logLevel === 'error'
        ? []
        : ['blockout/blockout.json', 'pack/calibration/scene.json'].map(f => join(ROOT, 'build', f));
    let soon;
    vite.watcher.add(built);
    vite.watcher.on('all', (_, f) => {
      if (built.includes(f)) {
        clearTimeout(soon);
        soon = setTimeout(() => vite.ws.send({ type: 'full-reload' }), 400);
      }
    });
    vite.middlewares.use('/__devnotes', async (req, res) => {
      const answer = (code, body) => {
        res.statusCode = code;
        res.setHeader('Content-Type', 'application/json');
        res.end(JSON.stringify(body));
      };
      // Only the game itself, on this computer, may leave notes: they end up in front of an agent that edits code.
      const host = req.headers.host ?? '';
      const here = /^(localhost|127\.0\.0\.1|\[::1\])(:\d+)?$/.test(host) && req.headers.origin === `http://${host}`;
      if (req.method !== 'POST' || !here || !req.headers['content-type']?.startsWith('application/json'))
        return answer(403, { error: 'Not allowed' });
      try {
        const parts = [];
        let size = 0;
        for await (const p of req) {
          size += p.length;
          if (size > 3e7) return answer(413, { error: 'The screenshot is too large' });
          parts.push(p);
        }
        const name = save(JSON.parse(Buffer.concat(parts).toString()));
        answer(200, { name });
        if (process.env.DEVNOTES_SEND === 'off') return; // for the automatic test
        send(name).then(
          state => vite.ws.send('devnotes:state', { state }),
          e => {
            vite.config.logger.error(`Dev note ${name} is saved, but T3 Code did not take it: ${e.message}`);
            vite.ws.send('devnotes:state', { state: 'failed' });
          },
        );
      } catch (e) {
        answer(400, { error: e.message });
      }
    });
  },
};
/** Stops any build that would ship this feature. */
const guard = {
  name: 'devnotes-guard',
  apply: 'build',
  generateBundle(_, bundle) {
    for (const [name, o] of Object.entries(bundle))
      if (/devnotes|__furniture/i.test(o.type === 'chunk' ? o.code : String(o.source)))
        this.error(`${name} contains the developer notes or the furniture mode. They must stay out of builds.`);
  },
};
export const devnotes = [server, guard];
