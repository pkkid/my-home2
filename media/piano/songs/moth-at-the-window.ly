\version "2.24.0"
% Notes: an original piece, written for this project. No other music was used.
song = "Moth at the Window"
subsong = ""
composer = "Written for this house"
global = { \key b \minor \time 3/4 }
right = {
  r4 fis''8 b'' cis'''4 | r4 fis''8 a'' b''4 | r4 fis''8 b'' d'''4 | r4 e''8 g'' b''4 |
  cis''2( fis'4 | d''4. cis''8 a'4 | b'2 d'4 | fis'4 a'2) |
  g'4.( a'8 b'4 | e''2 cis''4 | d''4 b'2 | cis''2.) |
  cis''2( fis'4 | d''4. e''8 fis''4 | e''2 b'4 | a'4 b'2) |
  g'4( b' e'' | fis''2 e''4 | d''4. c''8 b'4 | ais'2.) |
  <b' d''>2( <d'' fis''>4 | <cis'' e''>2 cis''4 | <d'' fis''>2 <fis'' a''>4 | <cis'' e''>2 a'4) |
  <d'' g''>2( <fis'' b''>4 | <fis'' a''>2 d''4 | <g' e''>4 <g' d''> <e' b'> | <g' b'>2.) |
  cis''2( fis'4 | d''4. cis''8 a'4 | b'2 d'4 | e'4 g' b') |
  d''4( cis'' b' | <fis' cis''>2.) | r4 fis''8 b'' cis'''4 | r4 e''8 g'' b''4 |
  r4 fis''8 b'' d'''4 | <fis' b'>2.\fermata \bar "|."
}
left = {
  <b, fis>2. | <g, d>2. | <b, fis>2. | <c g>2. |
  b,8 fis b cis' b fis | b,8 fis b d' b fis | g,8 d g b g d | g,8 d fis b fis d |
  e,8 b, e g b g | fis,8 cis fis a cis' a | c8 g c' e' c' g | fis,8 cis fis b ais fis |
  b,8 fis b d' b fis | a,8 fis b d' b fis | gis,8 e b e' b e | g,8 d b d' b d |
  e,8 b, g b g b, | fis,8 d a d' a d | c8 g b e' b g | fis,8 cis e ais e cis |
  g,8 d b d' b d | a,8 e a cis' a e | b,8 fis b d' b fis | a,8 fis a cis' a fis |
  g,8 d b d' b d | fis,8 d a d' a d | e,8 b, g b g b, | c8 g b e' b g |
  b,8 fis b cis' b fis | b,8 fis b d' b fis | g,8 d g b g d | c8 g b e' b g |
  e,8 b, e g b g | fis,8 cis fis b fis cis | <b, fis>2. | <c g>2. |
  <b, fis>2. | <b,, fis,>2.\fermata
}
rightHand = { \global \right }
leftHand = { \global \left }
staves = \new PianoStaff << \new Staff = "upper" { \clef treble \rightHand } \new Staff = "lower" { \clef bass \leftHand } >>
file = "moth-at-the-window"
staffsize = 21
pages = 2
\include "../page.ily"
