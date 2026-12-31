\version "2.24.0"
% Notes: Erik Satie, Gymnopedie no. 1 (1888), typeset by Evin Robertson for the Mutopia Project (Mutopia-2014/12/14-37), who placed it in the public domain:
% https://www.mutopiaproject.org/cgibin/piece-info.cgi?id=37. Changed here: played once, with the second ending.
song = "Gymnopédie No. 1"
subsong = "Lent et douloureux"
composer = "Erik Satie"
global =  {
  \key b \minor
  \time 3/4
}

% The original doesn't use a volta, and thus takes nearly twice as much paper.
% Change from volta to unfolded (for each voice to) make it look like the
% original.

top = \context Staff \relative c'' {
  \dynamicUp
  \stemUp
  \slurUp
  \override Hairpin.to-barline = ##f

   {
    R2. |
    R2. |
    R2. |
    R2. |
    s4 fis( \pp \< a |
    g fis cis |
    % The hairpin override is to align it with a previous hairpin
    b cis\! \once\override Hairpin.Y-offset = #7 d\> |
    \barNumberCheck #8
    a2. |
    fis2.\!) ~ |
    fis2. ~ |
    fis2. ~ |
    fis2. |
    s4 fis'\<( a | g fis cis |
    b cis  d\! |
    a2.\> |
    \barNumberCheck #17
    cis2. |
    fis2. |
    e,2.\!) ~ |
    e2. ~ |
    e2. |
    a4(\< b c |
    e d b |
    d c  b\! |
    \barNumberCheck #25
    d2.\> ~ |
    d2\!) d4(\< |
    e f g |
    a c,  d\! |
    e\> d b |
    d2.\! ~ |
    d2) d4  |
    \barNumberCheck #32

  } 
      g2.( \< |
      f2.\! |
      b,4 c f |
      e d c |
      e d c \> |
      f,2. |
      <c' a e c>2. |
      < d a f d>2.\!) \bar "|."
    
}

middle = \context Voice = "accomp" \relative c' {
  \override NoteColumn.horizontal-shift = #1
   {
    r4 <fis d b>2 |
    r4 <fis cis a>2 |
    r4 <fis d b>2 |
    r4 <fis cis a>2 |
    r4 <fis d b>2 |
    r4 <fis cis a>2 |
    r4 <fis d b>2 |
    r4 <fis cis a>2 |
    r4 <fis  d b>2\f |
    r4 <fis cis a>2 |
    r4 <fis d b>2 |
    r4 <fis cis a>2 |

    r4 <fis  d b>2\pp |
    r4 <fis cis a>2 |
    r4 <fis d b>2 |
    r4 <fis cis a>2 |
    r4 <fis cis a>2 |
    r4 <fis d b>2 |
    \change Staff=bass
    \stemUp
    r4 <b, g>2 |
    r4 <g' d b>2 |
    r4 <d a f>2

    r4 <e c a>2\p |
    r4 <e b g>2 |
    r4 <e b g d>2 |
    r4 <d a e c>2 |
    r4 <d a fis c>2 |
    r4 <f c a>2 |
    r4 <e c a>2 |
    r4 <e b g d>2 |
    r4 <d a e c>2 |
    r4 <d a fis c>2 |
  }
  
      \change Staff=treble
      \stemUp
      e4\rest <g e b>2 |
      e4\rest <a f d a>2 |
      d,4\rest <f c a>2 |
      d4\rest <a' e c>2 |
      d,4\rest <a' f c a>2 |
      a,4\rest <d a>4 <g d b> |
      s2. |
      s2. |
    
}

bottom = \context Staff \relative c {
  \stemDown

   {
    g2. |
    d2. |
    g2. |
    d2. |
    g2. |
    d2. |
    g2. |
    d2. |
    g2. |
    d2. |
    g2. |
    d2. |

    g2. |
    d2. |
    g2. |
    d2. |
    fis2. |
    b,2. |
    e2. |
    e2. |
    d2. |

    a2. |
    d2. |
    d2. |
    d2. |
    d2. |
    d2. |
    d2. |
    d2. |
    d2. |
    d2. |
  }
  
      \stemDown
      e,2. |
      e2. |
      e2. |
      e2. |
      e2. |
      << \context Voice = "othervoice" {c'4\rest b e} e,2. >> |
      \stemUp
      <g' a,>2. |
      <d a d,>2. |
    
}




rightHand = { \global \top }
leftHand = << { \global \bottom } \new Voice { \global \middle } >>
staves = \new PianoStaff << \new Staff = "upper" << \global \clef treble \top \middle >> \new Staff = "lower" << \global \clef bass \bottom >> >>
file = "gymnopedie"
staffsize = 20
pages = 2
\include "../page.ily"
