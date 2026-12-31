\version "2.24.0"
% Notes: an original piece, written for this project. No other music was used.
song = "Porch Light"
subsong = ""
composer = "Written for this house"
global = { \key d \minor \time 4/4 }
right = {
  R1 | r2 r4 a'8 d'' |
  f''4. e''8 d''4 a' | a'2 r8 d'' f'' e'' | d''4. c''8 bes'4 a' | d''4 cis''2 a'4 |
  f''4. g''8 a''4 e'' | f''4 d''2 a'4 | bes'4 g' a' cis'' | d''2. r4 |
  c''4. d''8 e''4 a' | g'2 r8 g' c'' d'' | e''4. f''8 d''4 c'' | e''2 c''4 a' |
  d''4. e''8 f''4 bes'' | a''4. g''8 f''4 c'' | d''4 bes' g' f'' | e''2 cis''4 r |
  <a' f''>4. e''8 d''4 a' | <f' a'>2 r8 d'' f'' g'' | a''4. g''8 d''4 bes' | g''4. f''8 e''4 c'' |
  f''4. e''8 c''4 a' | d''4. c''8 bes'4 f' | bes'4 a' g' e' | <d' f'>2. r4 |
  r4 a'8 d'' e''2 | <d' f' a'>1\fermata \bar "|."
}
left = {
  d8 a e' a d' a e' a | d8 a e' a d' a f a |
  d8 a f' a d' a f' a | bes,8 f d' a d' f a f | g,8 d bes d a d bes d | a,8 e d' e cis' e g e |
  c8 a d' a f' a d' a | bes,8 f d' a d' f a f | e8 bes d' bes a, e cis' g | d8 a f' a d' a f a |
  f,8 c a e' c' e' a c | e8 g c' g e' g c' g | d8 a c' a f' a c' a | a,8 e c' g c' e g e |
  bes,8 f d' bes f' bes d' bes | a,8 f c' f a f c' f | g,8 d bes f bes d f d | a,8 e g cis' g cis' e g |
  d8 a f' a d' a f' a | bes,8 f d' a d' f a f | g,8 d bes d a d bes d | c8 g bes e' bes e' g bes |
  f,8 c a e' c' e' a c | bes,8 f d' bes d' f bes f | g,8 d bes e a, e cis' g | d8 a f' a d' a f a |
  d8 a e' a d' a e' a | <d, a,>1\fermata
}
rightHand = { \global \right }
leftHand = { \global \left }
staves = \new PianoStaff << \new Staff = "upper" { \clef treble \rightHand } \new Staff = "lower" { \clef bass \leftHand } >>
file = "porch-light"
staffsize = 21
pages = 2
\include "../page.ily"
