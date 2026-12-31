// The faces of the mail: envelopes, cards, leaflets, and catalogs, all drawn here, with senders that do not exist. One unit is a millimeter. An address says no more than who it is for.
// ../../server/mail.ts has the list, what is junk, and the sizes. ink.ts has what they are drawn with, and more.ts the second half of them.
import { SIZES, type Piece } from '../../server/mail';
import { MORE } from './more';
import {
  type G,
  dice,
  say,
  many,
  fill,
  shape,
  disc,
  line,
  round,
  at,
  burst,
  fade,
  house,
  gutter,
  rake,
  pizza,
  mower,
  gnome,
  tooth,
  ship,
  flower,
  mattress,
  book,
  knives,
  shower,
  armchair,
  drop,
  bolt,
  wrench,
  crest,
  lake,
  drive,
  carpet,
  grass,
  cake,
  saw,
  disk,
  paper,
  folds,
  bars,
  stamp,
  paid,
  letter,
  written,
  note,
  HAND,
  TITLE,
  PLAIN,
  FAT,
  TYPE,
} from './ink';
export { inked } from './ink';

const PICTURES: Record<string, (g: G, w: number, h: number, seed: number) => void> = {
  water: letter({
    from: ['Mild Suburbia Water', 'We bring it. You pay for it.'],
    logo: drop,
    tint: '#1f6a99',
    bulk: ['FIRST CLASS', 'POSTAGE', 'PAID'],
    shout: (g, w, h) =>
      say(g, 'Your bill for this quarter is inside', w - 14, h - 12, { size: 4.6, color: '#1f6a99', align: 'right' }),
  }),
  power: letter({
    from: ['Suburban Light & Power', 'Statement enclosed'],
    logo: bolt,
    tint: '#8a5a06',
    bulk: ['FIRST CLASS', 'POSTAGE', 'PAID'],
    shout: (g, w, h) => {
      fill(g, '#eda81c', 0, h - 5, w, 5);
    },
  }),
  plumber: letter({
    paper: '#eef1ee',
    from: ['Drip & Sons, Plumbing', 'Under your sink since forever'],
    logo: wrench,
    tint: '#33505f',
    window: false,
    stamp: ['#5d8b6d', house],
    shout: (g, _w, h) =>
      say(g, 'Invoice. One leak, one long talk about it', 10, h - 9, { size: 4.6, slant: true, color: '#33505f' }),
  }),
  refund: letter({
    paper: '#d8c39a',
    from: ['Bureau of Overpaid Taxes', 'Department of Giving It Back'],
    logo: crest,
    tint: '#3f3a2a',
    bulk: ['OFFICIAL', 'MAIL', 'NO STAMP'],
    shout: (g, w, h) => {
      say(g, 'THIS IS NOT A BILL', w - 16, 52, { size: 7.4, font: TYPE, bold: true, align: 'right', color: '#3f3a2a' });
      say(g, 'Refund enclosed. We are as surprised as you are', w - 16, h - 13, {
        size: 3.8,
        font: TYPE,
        align: 'right',
        color: '#3f3a2a',
        wide: 96,
      });
    },
  }),
  town: letter({
    from: ['Town Office', 'Roads, Leaves, and Complaints'],
    logo: crest,
    tint: '#35564a',
    window: false,
    name: 'THE NEIGHBORS',
    stamp: ['#7d6a45', crest],
    shout: (g, _w, h) => say(g, 'About street sweeping day', 10, h - 10, { size: 5, color: '#35564a', bold: true }),
  }),
  friend: written('#f3ead2', ['#34607a', ship], 'The Neighbors', '#2d3b63', 'From your old friend'),
  birthday: (g, w, h, s) => {
    written('#d9c8e6', ['#b84a6b', cake], 'The Neighbors', '#5a2f6e')(g, w, h, s);
    say(g, 'Do not open before the day!', 12, h - 10, { size: 7, font: HAND, color: '#8a3a66', turn: -0.04 });
    for (const [x, y, c] of [
      [14, 20, '#d9598b'],
      [30, 32, '#e8a33a'],
      [20, 44, '#5a9ab8'],
    ] as [number, number, string][])
      disc(g, c, x, y, 3.4, 4.2);
  },
  wedding: (g, w, h, s) => {
    paper(g, '#fbf6ea', w, h, s);
    folds(g, w, h);
    g.strokeStyle = '#b99a55';
    g.lineWidth = 0.7;
    g.strokeRect(6, 6, w - 12, h - 12);
    g.strokeRect(7.6, 7.6, w - 15.2, h - 15.2);
    say(g, 'The Neighbors', w / 2, 76, { size: 14, font: TITLE, align: 'center', color: '#6b5423' });
    say(g, 'and whoever is hungry', w / 2, 88, { size: 7, font: TITLE, align: 'center', color: '#6b5423' });
    at(g, w / 2, 42, 14, cake);
    stamp(g, w - 33, 12, '#8a9f7b', flower('#fff'), s);
  },
  lake: (g, w, h, s) => {
    paper(g, '#fff', w, h, s);
    g.save();
    g.beginPath();
    g.rect(5, 5, w - 10, h - 10);
    g.clip();
    at(g, w / 2, h / 2, w / 2.9, lake);
    g.restore();
    say(g, 'Greetings', w / 2, 27, { size: 19, font: TITLE, align: 'center', color: '#fff' });
    say(g, 'from the lake', w / 2, 38, { size: 10, font: TITLE, align: 'center', color: '#fff' });
    say(g, 'The fish are winning. Back on Sunday!', w - 10, h - 9, {
      size: 6.4,
      font: HAND,
      align: 'right',
      color: '#fff',
    });
  },
  library: note(
    '#eef0e6',
    ['Your book is three years late.', '"How to Be On Time".', 'We are not angry.', 'We are just very quiet about it.'],
    book,
    '#27465a',
    6.6,
    'The Library',
  ),
  dentist: note(
    '#cfe9ea',
    ['It has been a while.', 'We both know it.', '', 'See you soon!'],
    tooth,
    '#23525c',
    8,
    'Your Dentist',
  ),
  neighbor: note(
    '#f8efb4',
    ['Hello next door!', 'Your frisbee is on my roof.', 'Again.', 'Nice throw, though.'],
    disk,
    '#2b3a63',
  ),
  hardware: (g, w, h, s) => {
    paper(g, '#f7ecd3', w, h, s);
    g.strokeStyle = '#8c3b22';
    g.lineWidth = 1;
    g.setLineDash([3.4, 2.4]);
    g.strokeRect(5, 5, w - 10, h - 10);
    g.setLineDash([]);
    at(g, w - 32, 30, 19, saw);
    say(g, 'Corner Hardware', 12, 21, { size: 11, font: TITLE, color: '#8c3b22', wide: 88 });
    say(g, '$5 OFF', 12, 51, { size: 25, font: FAT, color: '#33404a', wide: 86 });
    say(g, 'anything. Even the good nails', 12, 62, { size: 7, color: '#33404a' });
    say(g, 'No small print. That is it.', 12, 88, { size: 6, slant: true, color: '#8c3b22' });
    say(g, 'Good all year', w - 12, 88, { size: 6, align: 'right', bold: true, color: '#33404a' });
  },
  seeds: (g, w, h, s) => {
    paper(g, '#f3ecd6', w, h, s);
    fill(g, '#3e6b3a', 0, 0, w, 62);
    say(g, 'Dig This', w / 2, 36, { size: 36, font: TITLE, align: 'center', color: '#fbf4dc' });
    say(g, 'Seeds, bulbs, and hope. Spring catalog', w / 2, 52, { size: 8.6, align: 'center', color: '#dfe8c8' });
    const r = dice(s);
    for (let i = 0; i < 17; i++)
      at(
        g,
        16 + i * 10.6,
        124 + (i % 3) * 17 + r() * 10,
        23 + r() * 12,
        flower(['#d8483c', '#e98fb0', '#f3f0e6', '#7a5fb0', '#ee9b2d'][i % 5], i % 5 === 2 ? '#e2a21e' : '#5a3a1c'),
        (r() - 0.5) * 0.3,
      );
    fill(g, '#6b4a30', 0, 186, w, h - 186);
    fade(g, 'rgb(0 0 0 / 0%)', 'rgb(0 0 0 / 35%)', 0, 186, w, h - 186);
    many(
      g,
      ['The tomato that forgives you', 'Peonies: worth the wait, they say', 'What deer will eat this year'],
      w / 2,
      208,
      14,
      { size: 9.6, align: 'center', color: '#f7edd2' },
    );
    say(g, 'THE NEIGHBORS', 12, h - 8, { size: 4.2, font: PLAIN, color: '#e9dcc0' });
  },

  mattress: letter({
    from: ['Office of Final Notices'],
    tint: '#8f1717',
    bulk: ['PRESORTED', 'POSTAGE PAID', 'BY YOU, REALLY'],
    shout: (g, w, h) => {
      fill(g, '#c01818', 132, 44, w - 132, 27);
      say(g, 'FINAL NOTICE', w - 8, 64, { size: 18, font: FAT, color: '#fff', align: 'right', wide: 94 });
      say(g, 'of our spring mattress sale', w - 8, 79, { size: 4, align: 'right', color: '#8f1717' });
      at(g, w - 22, h - 14, 11, mattress);
    },
  }),
  card: letter({
    paper: '#e9eef6',
    from: ['Platinum Titanium Bank'],
    tint: '#213f77',
    name: 'CURRENT RESIDENT',
    shout: (g, w, h) => {
      round(g, '#213f77', w - 90, 38, 54, 34, 3);
      round(g, '#d9b14a', w - 84, 50, 9, 7, 1.4);
      say(g, '0000 0000 0000 0000', w - 84, 65, { size: 4, font: TYPE, color: '#dfe6f4' });
      say(g, 'YOU ARE PRE-APPROVED!', w - 12, h - 18, { size: 9, bold: true, color: '#213f77', align: 'right' });
      say(g, 'for 39.9% interest, and rising', w - 12, h - 10, { size: 3.8, color: '#556', align: 'right' });
    },
  }),
  warranty: letter({
    from: ['Mower Protection Dept.'],
    logo: mower,
    tint: '#5c4a12',
    name: 'OWNER OF A MOWER',
    shout: (g, w, h) => {
      fill(g, '#f3c614', 0, h - 17, w, 17);
      say(g, 'YOUR WARRANTY IS ABOUT TO EXPIRE. We tried to reach you', w / 2, h - 6, {
        size: 7.4,
        bold: true,
        align: 'center',
        color: '#222',
        wide: w - 16,
      });
    },
  }),
  urgent: letter({
    paper: '#d8c39a',
    from: ['Records Department', 'Second Floor'],
    logo: crest,
    tint: '#3f3a2a',
    name: 'CURRENT RESIDENT',
    bulk: ['BULK RATE', 'POSTAGE PAID', 'NOT OFFICIAL'],
    shout: (g, w, h) => {
      say(g, 'URGENT', w - 16, 54, { size: 15, font: TYPE, bold: true, align: 'right', color: '#9b1d1d' });
      say(g, 'IMPORTANT DOCUMENTS ENCLOSED', w - 16, 64, {
        size: 5.4,
        font: TYPE,
        bold: true,
        align: 'right',
        color: '#3f3a2a',
        wide: 96,
      });
      say(g, '(about gutters)', w - 16, h - 11, { size: 3.3, font: TYPE, align: 'right', color: '#6b6248' });
    },
  }),
  check: letter({
    from: ['Cash Now Center'],
    tint: '#2c6e49',
    name: 'LUCKY RESIDENT',
    shout: (g, _w, h) => {
      fill(g, '#d5ead9', 128, 40, 102, 44);
      g.strokeStyle = '#2c6e49';
      g.lineWidth = 0.7;
      g.strokeRect(130, 42, 98, 40);
      say(g, 'PAY TO: YOU', 134, 52, { size: 5.4, font: TYPE, bold: true, color: '#1f4d33' });
      say(g, '$10,000.00', 224, 63, { size: 9, font: TYPE, bold: true, align: 'right', color: '#1f4d33' });
      say(g, 'THIS IS NOT A CHECK', 134, 78, { size: 3, font: TYPE, color: '#4b7a5e' });
      say(g, 'CHECK ENCLOSED*', 226, h - 10, { size: 7, bold: true, align: 'right', color: '#2c6e49' });
    },
  }),
  handmade: (g, w, h, s) => {
    paper(g, '#fdf6df', w, h, s);
    folds(g, w, h);
    many(g, ['To my dear friend', 'CURRENT RESIDENT', 'You will want to see this!'], 44, 66, 11, {
      size: 10,
      font: HAND,
      color: '#2a49b8',
      turn: 0,
    });
    line(g, '#2a49b8', 0.8, [
      [44, 81],
      [110, 79.5],
    ]);
    paid(g, w - 36, 9);
    say(g, 'Printed by Everbeige Vinyl Siding. 400,000 copies', w - 8, h - 6, {
      size: 3,
      align: 'right',
      color: '#8a8470',
      font: PLAIN,
    });
  },
  rake: (g, w, h, s) => {
    paper(g, '#ffe24d', w, h, s);
    for (let i = 0; i < 24; i++)
      if (i % 2)
        shape(g, '#ffd21c', [
          [w * 0.76, h * 0.5],
          [w * 0.76 + Math.cos((i * Math.PI) / 12) * 260, h * 0.5 + Math.sin((i * Math.PI) / 12) * 260],
          [w * 0.76 + Math.cos(((i + 1) * Math.PI) / 12) * 260, h * 0.5 + Math.sin(((i + 1) * Math.PI) / 12) * 260],
        ]);
    burst(g, '#fff', w * 0.76, h * 0.5, 47);
    at(g, w * 0.76, h * 0.5, 35, rake);
    say(g, 'YOU MAY ALREADY', 10, 34, { size: 17, font: FAT, color: '#c01818', wide: 112 });
    say(g, 'HAVE WON', 10, 62, { size: 30, font: FAT, color: '#c01818', wide: 112 });
    say(g, 'A RAKE!', 10, 95, { size: 34, font: FAT, color: '#1d3f8f', wide: 112 });
    say(g, 'Or a chance to win a chance to win a rake', 10, 110, { size: 6.4, bold: true });
    say(g, 'Current Resident is one of only 9 million finalists', 10, h - 9, { size: 4.4, color: '#5a4a10' });
  },
  pizza: (g, w, h, s) => {
    paper(g, '#c4281c', w, h, s);
    at(g, w - 48, h * 0.48, 50, pizza);
    say(g, 'Big Slice Pizza', 10, 28, { size: 21, font: TITLE, color: '#fff3d6', wide: 118 });
    say(g, '2 FOR 1', 10, 68, { size: 36, font: FAT, color: '#ffd84a', wide: 112 });
    say(g, 'if you buy three', 10, 80, { size: 8, color: '#fff3d6' });
    g.strokeStyle = '#fff3d6';
    g.lineWidth = 0.8;
    g.setLineDash([3, 2]);
    g.strokeRect(10, 92, 108, 36);
    g.setLineDash([]);
    say(g, 'Free olive with any pizza', 16, 107, { size: 8.4, color: '#fff3d6', bold: true });
    say(g, 'All coupons expired in March', 16, 119, { size: 5.4, color: '#ffd84a' });
  },
  houses: (g, w, h, s) => {
    paper(g, '#fbe9a8', w, h, s);
    say(g, 'We buy houses!', 10, 24, { size: 16, font: HAND, color: '#1a1a1a' });
    say(g, 'Even yours.', 10, 40, { size: 13, font: HAND, color: '#b3261c' });
    at(g, w - 34, 48, 27, house);
    many(g, ['Cash. Fast. Today.', 'We are parked outside.', 'We like the porch.'], 10, 58, 9.4, {
      size: 7.6,
      font: HAND,
      color: '#1a1a1a',
    });
    bars(g, 12, h - 9, s, 40);
  },
  driveway: (g, w, h, s) => {
    paper(g, '#fff', w, h, s);
    g.save();
    g.beginPath();
    g.rect(0, 0, w, 100);
    g.clip();
    at(g, w / 2, 50, w / 2.9, drive);
    g.restore();
    say(g, 'Is your driveway lonely?', 10, 24, { size: 19, font: TITLE, color: '#fff', wide: w - 20 });
    say(g, 'Seal it. Love it. Do it again next year', 10, 116, { size: 10, bold: true, color: '#33404a' });
    say(g, 'Blacktop Brothers. We were just in the neighborhood', 10, 128, { size: 6, color: '#666' });
  },
  cruise: (g, w, h, s) => {
    paper(g, '#fff', w, h, s);
    fade(g, '#3aa0d8', '#c7ecf6', 0, 0, w, 66);
    fade(g, '#1c7fb0', '#0f5580', 0, 64, w, h - 64);
    disc(g, '#ffe27a', 26, 22, 10);
    at(g, w - 48, 54, 40, ship);
    say(g, 'FREE CRUISE!', 9, 53, { size: 17, font: FAT, color: '#fff', wide: 60 });
    say(g, 'You have been chosen, Resident', 9, 82, { size: 7.6, bold: true, color: '#fff' });
    say(g, 'Boat, water, and meals not included', 9, 93, { size: 5, color: '#cfe8f4' });
  },
  carpet: (g, w, h, s) => {
    paper(g, '#e4f1f6', w, h, s);
    at(g, w - 52, 74, 46, carpet);
    say(g, '3 ROOMS', 10, 38, { size: 30, font: FAT, color: '#8a2f45', wide: 100 });
    say(g, 'for the price of 4', 10, 54, { size: 13, bold: true, color: '#27506a' });
    many(g, ['We steam it.', 'We dry it.', 'We talk the whole time.'], 10, 76, 12, { size: 8.6, color: '#27506a' });
    fill(g, '#8a2f45', 0, h - 17, w, 17);
    say(g, 'The Carpet People. We own none', w / 2, h - 5.6, { size: 8.4, align: 'center', color: '#fff', bold: true });
  },
  lawn: (g, w, h, s) => {
    paper(g, '#f1f7e4', w, h, s);
    at(g, w - 40, 56, 34, grass);
    say(g, 'Your lawn called.', 9, 23, { size: 14, font: TITLE, color: '#2f5a26' });
    say(g, 'It is worried.', 9, 39, { size: 14, font: TITLE, color: '#2f5a26' });
    many(g, ['Green & Greener Lawn Care', 'First visit free. Just the one'], 9, 82, 8, {
      size: 6,
      color: '#466b3c',
      wide: 60,
    });
  },
  knives: (g, w, h, s) => {
    paper(g, '#f0ede6', w, h, s);
    burst(g, '#d42a1e', w - 54, 72, 52);
    at(g, w - 54, 80, 40, knives);
    say(g, 'FREE*', 10, 50, { size: 44, font: FAT, color: '#d42a1e', wide: 96 });
    say(g, 'STEAK KNIVES', 10, 74, { size: 17, font: FAT, color: '#222', wide: 96 });
    say(g, 'They cut through shoes!', 10, 90, { size: 8.4, bold: true });
    say(g, 'Why would you cut shoes?', 10, 101, { size: 6.4, slant: true });
    say(g, '* not free', 10, h - 10, { size: 4 });
  },
  shower: (g, w, h, s) => {
    paper(g, '#dfeef2', w, h, s);
    at(g, w - 46, 68, 52, shower);
    say(g, 'Shower Doors!', 10, 34, { size: 21, font: TITLE, color: '#1f5568', wide: 112 });
    say(g, 'Now with doors', 10, 50, { size: 11, bold: true, color: '#1f5568' });
    many(g, ['Open them. Close them.', 'That is really all there is to it.'], 10, 76, 11, {
      size: 7.6,
      color: '#33535e',
    });
    round(g, '#e07b22', 10, 104, 84, 22, 4);
    say(g, 'CALL IN THE NEXT 9 MINUTES', 52, 118, { size: 6.6, bold: true, align: 'center', color: '#fff' });
  },
  gutters: (g, w, h, s) => {
    paper(g, '#2f7fae', w, h, s);
    fade(g, '#66b2d9', '#d7ecf3', 0, 58, w, 130);
    fill(g, '#f3f0e8', 0, 188, w, h - 188);
    g.save();
    g.beginPath();
    g.rect(0, 58, w, 130);
    g.clip();
    at(g, 108, 124, 92, gutter);
    g.restore();
    say(g, 'GUTTERS', w / 2, 42, { size: 44, font: FAT, align: 'center', color: '#fff', wide: w - 18 });
    say(g, 'WEEKLY', w - 11, 54, { size: 9, bold: true, align: 'right', color: '#ffe27a' });
    say(g, 'Our 1,204th issue', 11, 54, { size: 6.4, color: '#dbeef7' });
    say(g, 'Ten downspouts that', 11, 206, { size: 13.4, bold: true, color: '#1d4d6b' });
    say(g, 'will make you weep', 11, 220, { size: 13.4, bold: true, color: '#1d4d6b' });
    many(g, ['Leaves: friend or foe? Foe', 'Centerfold: a really clean one'], 11, 235, 9, { size: 7.2, color: '#444' });
    say(g, 'CURRENT RESIDENT', w - 11, h - 7, { size: 4, font: PLAIN, align: 'right', color: '#555' });
  },
  gnomes: (g, w, h, s) => {
    paper(g, '#8fbf62', w, h, s);
    fade(g, '#bfe3f0', '#e9f4dc', 0, 0, w, 140);
    disc(g, '#7bb052', 40, 176, 110, 60);
    disc(g, '#6aa045', 170, 186, 110, 62);
    for (const [x, y, z] of [
      [40, 150, 22],
      [160, 148, 24],
      [100, 176, 52],
    ])
      at(g, x, y, z, gnome);
    say(g, 'Gnomes & More', w / 2, 32, { size: 26, font: TITLE, align: 'center', color: '#8c2219', wide: w - 16 });
    say(g, 'Mostly gnomes', w / 2, 46, { size: 10, align: 'center', color: '#3c5a2a', bold: true });
    fill(g, '#8c2219', 0, h - 27, w, 27);
    say(g, 'They watch your yard. All of it. Always', w / 2, h - 10, {
      size: 9,
      align: 'center',
      color: '#fff',
      wide: w - 16,
    });
  },
  beige: (g, w, h, s) => {
    paper(g, '#dccdb0', w, h, s);
    fill(g, '#e6dac1', 0, 62, w, 138);
    fill(g, '#c7b592', 0, 170, w, 36);
    at(g, w / 2, 134, 58, armchair);
    say(g, 'Modern Beige', w / 2, 38, { size: 30, font: TITLE, align: 'center', color: '#8d7a56', wide: w - 18 });
    say(g, 'The magazine for people who like it quiet', w / 2, 53, { size: 7, align: 'center', color: '#8d7a56' });
    many(
      g,
      ['Sand, oat, or biscuit? We compare', 'A pillow that asks for nothing', 'Reader story: "I tried white once"'],
      w / 2,
      222,
      12,
      { size: 8.6, align: 'center', color: '#7a6844' },
    );
  },
};

/** Draws one piece from its upper left corner, a millimeter for each unit. */
export function face(g: G, p: Piece, seed: number) {
  const [w, h] = SIZES[p.shape];
  g.save();
  g.beginPath();
  g.rect(0, 0, w, h);
  g.clip();
  (PICTURES[p.id] ?? MORE[p.id])?.(g, w, h, seed);
  g.restore();
}
/** The other side: plain, and with a flap if it is an envelope. */
export function back(g: G, w: number, h: number) {
  paper(g, '#f1eee5', w, h, 5);
  shape(g, 'rgb(90 80 60 / 8%)', [
    [0, 0],
    [w / 2, h * 0.55],
    [w, 0],
  ]);
  line(g, 'rgb(90 80 60 / 25%)', 0.6, [
    [0, 0],
    [w / 2, h * 0.55],
    [w, 0],
  ]);
}
/** A little yellow note that says what a pile is for. */
export function label(g: G, w: number, h: number, text: string, color: string) {
  fill(g, '#f6e27a', 0, 0, w, h);
  fade(g, 'rgb(120 100 20 / 14%)', 'rgb(255 255 255 / 0%)', 0, 0, w, h * 0.3);
  say(g, text, w / 2, h * 0.66, { size: h * 0.46, font: HAND, align: 'center', color, wide: w * 0.86 });
}
