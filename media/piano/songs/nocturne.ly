\version "2.24.0"
% Notes: Chopin, Nocturne op. 9 no. 2, bars 1 to 16, set by hand for this project. The melody is Chopin's single line; bass and harmony were checked note by note
% against the edition of Aug. Cranz, Leipzig 1905 (archive.org, nocturneop9no200chop), which is in the public domain. The last bar is our own ending.
song = "Nocturne in E-flat major"
subsong = "Op. 9, No. 2"
composer = "Frédéric Chopin"
global = { \key es \major \time 12/8 }
turnUp = { \grace { des''16 c'' b' c'' } }
right = {
  \partial 8 bes'8 |
  g''4.~ g''8 f'' g'' f''4. es''4 bes'8 |
  g''4 c''8 \turnUp c'''4 g''8 bes''4. as''4 g''8 |
  f''4. g''4 d''8 es''4. c''4. |
  bes'8 d''' c''' bes''16 as'' g'' as'' c'' d'' es''4. r4 bes'8 |
  g''4. f''16 g'' \grace { f''32 g'' } f''16 e'' f'' g'' f''8 es''4 r16 f'' \grace { es''32 f'' } es''16 d'' es'' f'' |
  g''16 b' c'' des'' c'' f'' e'' as'' g'' des''' c''' g'' bes''4. as''4 g''8 |
  f''8 r16 f'' g''32 f'' e'' f'' g''8 g'' d'' es''4. c''4. |
  bes'8 d''' c''' bes''16 as'' g'' as'' c'' d'' es''4. r8 d'' es'' |
  f''4. g''4 f''8 f''4. c''4. |
  es''8 es'' es'' es'' d''16 es'' f''16. es''32 es''4. bes'4. |
  bes''4. a''4 g''8 f''4. d''4. |
  <g' es''>4. <a' d''>8 <a' c''> <a' d''> <f' bes'> f' <f' b'> <ges' b'> g' <as' bes'> |
  g''4 a'16 bes' ces'' bes' cis'' d'' g''16. f''32 f''4 es''8 r16 f'' \grace { es''32 f'' } es''16 d'' es'' f'' |
  g''4 c''8 \turnUp c'''4 g''8 bes''4. as''4 g''8 |
  f''4. g''4 d''8 es''4. c''4. |
  bes'8 d''' c''' bes''16 as'' g'' as'' c'' d'' es''4. r4. |
  <g' bes' es''>2. <g bes es'>2.\fermata \bar "|."
}
one = { es,8 <g es'> <bes es' g'> es <as d'> <ces' d' as'> es, <g es'> <bes es' g'> d, <g es'> <bes es' g'> | }
two = { c,8 <g e'> <e' g'> c <g e'> <c' e' bes'> f, <f des'> <bes des' e'> f, <f c'> <as c' f'> | }
three = { bes,8 <f d'> <bes d' as'> b, <g f'> <d' f' g'> c <g es'> <c' es' g'> a, <ges es'> <c' es' ges'> | }
four = { bes,8 <f es'> <bes es' as'> bes,, <f d'> <bes as'> es, <g es'> <bes es' g'> es <g es'> <bes es' g'> | }
left = {
  \partial 8 r8 | \one \two \three \four \one \two \three \four
  bes,8 <f d'> <bes d' f'> bes, <f d'> <bes d' f'> a, <f c'> <a f'> a, <f c'> <a f'> |
  as,8 <es as c'> <as c'> as,, <es as ces'> <as ces' es'> es, <g es'> <bes es' g'> es <g es'> <bes es' g'> |
  e,8 <e des'> <bes des' g'> e, <e c'> <bes c' g'> f, <f es'> <c' es' f'> g, <g d'> <bes d' g'> |
  c,8 <g es'> <c' g'> f, <f es'> <c' es' f'> <bes, f bes d'> <as d'> <g d'> <ges d'> <f g d'> <f d'> |
  es,8 <g es'> <bes es' g'> es <as d'> <bes d'> es <g es'> <bes g'> d <g es'> <bes g'> |
  \two \three
  bes,8 <f es'> <bes es' as'> bes,, <f d'> <bes as'> es, <g es'> <bes es' g'> es <g es'> <bes es' g'> |
  <es, bes,>2. <es, bes,>2.\fermata
}
rightHand = { \global \right }
leftHand = { \global \left }
staves = \new PianoStaff << \new Staff = "upper" { \clef treble \rightHand } \new Staff = "lower" { \clef bass \leftHand } >>
file = "nocturne"
staffsize = 20
pages = 2
\include "../page.ily"
