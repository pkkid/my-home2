// Which names may stand on a public list. Only the service reads this file, so the words in it never reach a page. They are turned by 13 letters, so that nobody has to read them here either.
import { LONG } from './ranks.ts';

const FAIR = /^[\p{Script=Latin}\d][\p{Script=Latin}\d '’-]*$/u; // no dots, slashes, or signs, so no addresses of any kind
const turn = (s: string) => s.replace(/[a-z]/g, c => String.fromCharCode(((c.charCodeAt(0) - 84) % 26) + 97));
/** Bad wherever they are in a name. */
const PARTS = turn(
  'shpx shpk shxre cuhpx cuhx fuvg fpurvff fpurvffr neffpu onfgneq ovgpu juber fyhg phag avttre avttn snttbg cbea chffl cravf intvan qvyqb obare oybjwbo unaqwbo wrexbss wnpxbss znfgheo betnfz grfgvpyr fpebghz ohggcyht nffubyr nefrubyr qhznff wnpxnff cvffbss zbgures nany1 nahf erpghz encvfg envcr zbyrfg crqbcuvyr crqbsvyr anmv uvgyre tbrevat uvzzyre xxx puvax tbbx juvgrcbjre urvyuvgyre genaal ergneq fcnfgvp jnaxre jnaxre obyybpx gjng avccyr obbovrf gvggvrf fjnfgvxn uraqnv chgn1 zvreqn chgnva fnybcr zreqr pbaaneq ervpu fpujhpugry ubzb1 xvyyl xvyylbhefrys uheraf uher1 svpxra svpxre jvpufr zhfpuv onyyfnpx phzfubg ahgfnpx fchax1 pbpxfhpx qvpxurnq qvpxfhpx fhpxqvpx fhpxpbpx ovtqvpx ovtpbpx fzrtzn trarabpvqr greebevfg vfvf1',
)
  .split(' ')
  .filter(w => !/\d/.test(w))
  .map(w => new RegExp(w.replace(/(.)\1*/g, (all, c) => (all.length > 1 ? `${c}{2,}` : `${c}+`)))); // also with letters drawn out
/** Bad only as a word of their own, because they are a part of ordinary names. */
const WORDS = new Set(
  turn(
    'nff nefr nffrf pbpx pbpxf qvpx qvpxf phz phzf gvg gvgf snt sntf ubzb qlxr pbba fcvp xvxr jbc tbbx encr frk frkl nahf nany pbpnvar urebva cvff cvffl penc ghea puvax cnxv wnc ab1 wrj xxx ff fbo shx shd fgsh jgs zvys xvyy chgn uher svpx fnh avt avttre nelna cbb cbbc jnax fchax obaqntr sryynr phagf cravf',
  ).split(' '),
);
const LEET: Record<string, string> = { 0: 'o', 1: 'i', 3: 'e', 4: 'a', 5: 's', 7: 't', 8: 'b', 9: 'g' };
const plain = (s: string) => s.normalize('NFKD').replace(/\p{M}/gu, '').toLowerCase();

/** The name as it will be shown, or null if it cannot be. */
export function name(v: unknown): string | null {
  if (typeof v !== 'string' || v.length > 60) return null;
  const s = v.normalize('NFC').replace(/\s+/g, ' ').trim();
  if (!s || [...s].length > LONG || !FAIR.test(s) || !/\p{L}/u.test(s) || (s.match(/\d/g)?.length ?? 0) > 3)
    return null;
  return rude(s) ? null : s;
}
/** Also when it is written with numbers, or with gaps. */
export function rude(s: string) {
  const all = plain(s);
  for (const text of [all, all.replace(/\d/g, d => LEET[d] ?? ''), all.replace(/\d/g, '')]) {
    const run = text.replace(/[^a-z]/g, '');
    const words = text.split(/[^a-z]+/).filter(Boolean);
    if (
      PARTS.some(p => p.test(run)) ||
      words.some(w => WORDS.has(w)) ||
      (words.every(w => w.length < 3) && WORDS.has(run))
    )
      return true;
  }
  return false;
}
