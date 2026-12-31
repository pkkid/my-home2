\version "2.24.0"
% Notes: an original piece, written for this project. No other music was used.
song = "Wasps in the Eaves"
subsong = ""
composer = "Written for this house"
global = { \key g \minor \time 3/4 }
runR = { g'8 bes' d'' bes' g'' d'' | f'8 a' d'' a' f'' d'' | es'8 g' c'' g' es'' c'' | d'8 fis' a' c'' d'' fis'' |
  g''8 d'' bes'' d'' g'' d'' | as''8 es'' c''' es'' as'' es'' | g''8 es'' c'' g' es'' c'' | }
runL = { <g, g>4-. r <g, g>-. | <f, f>4-. r <f, f>-. | <es, es>4-. r <es, es>-. | <d, d>4-. r <d, d>-. |
  <g, g>4-. r <g, g>-. | <as, as>4-. r <as, as>-. | <c, c>4-. r <c, c>-. | }
right = {
  d''8 es'' d'' cis'' d''4-. | r8 d'' es'' d'' cis'' d'' | bes''8 a'' g'' fis'' g''4-. | r8 fis'' g'' a'' fis'' d'' |
  \repeat volta 2 {
    g''4.-> d''8 es'' d'' | c''8 bes' a' bes' c'' d'' | es''4.-> c''8 d'' c'' | bes'8 a' g' a' bes' c'' |
    d''4.-> bes'8 c'' bes' | a'8 g' fis' g' a' bes' | a'8 d'' fis'' a'' c''' a'' |
  } \alternative { { bes''8 a'' g'' fis'' es'' d'' | } { fis''8 es'' d'' c'' bes' a' | } }
  \repeat volta 2 { \runR fis''8 d'' c'' a' fis' d' | }
  <g' es''>2.( | <as' f''>2 <bes' g''>4 | <g' es''>2.) | <d'' bes''>2( <bes' g''>4 |
  <c'' as''>2. | <bes' g''>2 <bes' d''>4) | <a' es''>2( c''4 | <fis' d''>2.) |
  g''2( <es'' c'''>4 | <d'' bes''>2.) | <c'' a''>2( <c'' f''>4 | <f' d''>2.) |
  <g' es''>2( <bes' g''>4 | <c'' as''>2 <as' es''>4 | <a' fis''>2 <c'' a''>4) | d''8 es'' d'' cis'' d''4-. |
  d''8 es'' fis'' es'' d'' c'' | es''8 fis'' g'' fis'' es'' d'' | fis''8 g'' a'' g'' fis'' es'' | g''8 a'' bes'' c''' a'' fis'' |
  <bes' g''>4.-> d''8 es'' d'' | c''8 bes' a' bes' c'' d'' | <g' es''>4.-> c''8 d'' c'' | bes'8 a' g' a' bes' c'' |
  <f' d''>4.-> bes'8 c'' bes' | a'8 g' fis' g' a' bes' | a'8 d'' fis'' a'' c''' a'' | bes''8 a'' g'' fis'' es'' d'' |
  \runR fis''8 d'' fis'' a'' c''' a'' |
  <bes' g''>4.-> d''8 es'' d'' | <bes' g''>4.-> es''8 f'' es'' | <c'' as''>4.-> es''8 f'' es'' | fis''8 a'' c''' a'' fis'' d'' |
  bes''8 a'' g'' fis'' g'' d'' | es''8 d'' c'' bes' a' fis' | <bes' d'' g''>4-> r <a' c'' fis''>-> | <g' d'' g''>4-> r r \bar "|."
}
left = {
  <g,, g,>4-. r r | r4 <g, d>-. <g, d>-. | <es, es>4-. r r | <d, d>4-. <fis c'>-. <fis c'>-. |
  \repeat volta 2 {
    g,4 <d bes>-. <d bes>-. | g,4 <d bes>-. <d bes>-. | c4 <g es'>-. <g es'>-. | a,4 <g c'>-. <g c'>-. |
    bes,4 <f d'>-. <f d'>-. | a,4 <es c'>-. <es c'>-. | d4 <fis c'>-. <fis c'>-. |
  } \alternative { { d4 <fis c'>-. d-. | } { d4 <fis c'>-. d-. | } }
  \repeat volta 2 { \runL <d, d>4-. <d, d>-. <d, d>-. | }
  es8 g bes es' bes g | d8 f bes d' bes f | c8 es g c' g es | bes,8 d g bes g d |
  as,8 es as c' as es | g,8 d g bes g d | a,8 es a c' a es | d8 fis a c' a fis |
  c8 es g c' g es | bes,8 d g bes g d | f8 a c' f' c' a | bes,8 d f bes f d |
  es8 g bes es' bes g | as,8 c es as es c | d8 fis a c' a fis | <d, d>4-. r r |
  <d, d>4-. r <d, d>-. | <es, es>4-. r <es, es>-. | <fis, fis>4-. r <fis, fis>-. | <a, a>4-. <d, d>-. <d, d>-. |
  <g, g>4 <bes d'>-. <bes d'>-. | g,4 <d bes>-. <d bes>-. | c4 <g es'>-. <g es'>-. | a,4 <g c'>-. <g c'>-. |
  bes,4 <f d'>-. <f d'>-. | a,4 <es c'>-. <es c'>-. | d4 <fis c'>-. <fis c'>-. | d4 <fis c'>-. d-. |
  \runL <d, d>4-. <d, d>-. <d, d>-. |
  <g, g>4-. r <g, g>-. | <es, es>4-. r <es, es>-. | <as, as>4-. r <as, as>-. | <d, d>4-. r <d, d>-. |
  <g, g>4-. <g, g>-. r | <c, c>4-. <d, d>-. r | <d, d>4-> r <d, d>-> | <g,, g,>4-> r r
}
rightHand = { \global \right }
leftHand = { \global \left }
staves = \new PianoStaff << \new Staff = "upper" { \clef treble \rightHand } \new Staff = "lower" { \clef bass \leftHand } >>
file = "wasps-in-the-eaves"
staffsize = 17
pages = 2
\include "../page.ily"
