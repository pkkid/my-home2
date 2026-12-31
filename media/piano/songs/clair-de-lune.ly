\version "2.24.0"
% Notes: Claude Debussy, Clair de lune from the Suite bergamasque (E. Fromont, 1905), typeset by Keith OHara for the Mutopia Project (Mutopia-2010/12/21-1778), who
% placed it in the public domain: https://www.mutopiaproject.org/cgibin/piece-info.cgi?id=1778. Shortened here: bars 1 to 26, then 51 to the end.
song = "Clair de lune"
subsong = "Suite bergamasque, No. 3"
composer = "Claude Debussy"
\include "english.ly"

% restrain the slope of the beams
oflat = {
  \once\override Beam.damping = #3
}
% Change staff
cu = { \change Staff = "upper" }
cl = { \change Staff = "lower" }
% Suspend collision resolution so notes line up
lu = {\once \override NoteColumn.ignore-collision = ##t }
% simpler sustain commands
sd =  s8\sustainOn 
su =  s8\sustainOff
sv =  s8\sustainOff\sustainOn

\parallelMusic #'(rhUpRed rhDownGreen lhUpBlue lhDownGrey)
{
  \tempo"Andante très expressif"
  \slurUp \phrasingSlurUp 
  r8\pp \cl <f af>\( \cu <f' af> ~ <f af> 4. <df f>4.\) ~ |
  \stemDown \tieDown s8*9 |
  \dynamicUp \stemUp r8 \lu <f af>4 ~ <f af>2. |
  \dynamicUp \stemDown s8*9_\markup\italic"con sordina" |

  <df f>8\( <c ef> <df f> <c ef>2.\) ~ |
  s8*9 |
  <gf bff>2.~<gf bff>4. |
  s8*9 |

  <c ef>8\( <bf df> <c ef> \stemUp\tieUp\tuplet 2/3 {df f~} \tuplet 2/3 {f df~} |
  s4.  bf'2._~ |
  <f af>2.~<f af>4. |
  s8*9 |

  <df>8 <af c> <bf df> <af c>2.\) ~ |
  bf8 s1 |
  <ef gf>2.~<ef gf>4. |
  s8*9 |

  c8\( bf c bf ef bf af bf af ~ |
  gf2. gf4. |
  ef2. ef4. |
  df2. c4. |

  af8 gf af gf4. f4.\) ~ |
  ef2. ef4. |
  \clef bass df2. c4. |
  \clef bass bf2. a4. |

  f8\( f gf f bf f ef f ef ~ |
  df2.~df4. |
  bf2.^~bf4. |
  af2. gf4. |

  ef8 df ef df4. c4. |
  bf2. af4.|
  af2. gf4. |
  f2. \tuplet 2/3 {ef8 af,~} |

  

  r8 <f, af>4 \stemNeutral\tieNeutral <f'' af>4. <df f>\) ~ |
  s8*9 |
  s8*9 \clef treble |
  \stemNeutral \once\override Beam.positions = #'(3 . 3.5)
  <df, af'>8 \cu <f' af> \cl \clef treble <f' af>~<f af>2. |

  \stemUp\tieUp <df f>8\( ef f ef2.\) ~ |
  r8 <gf' bf>4~<gf bf>2. |
  \clef bass r8 <df gf bf df>4 ~ <df gf bf df>2. |
  \clef bass \stemDown <gf,, df'>2. s4. |

  ef8\( <df df,> <ef ef,> <af df, af>4. <f df f,>\) ~|
  s8 af4 s2. |
  r8 <f af>4 <df' f>4. <af df> |
  <f df'>2. s4. |

  f8\( ef f ef4. df\) ~ |
  r8 <gf bf>4~<gf bf>2. |
  r8 <df, gf bf df>4 ~ <df gf bf df>2. |
  <gf df'>2. s4. |

  df8\( <df df,>\< <ef ef,> \tuplet 2/3 {<bf' bf,>\! <af af,>~} \tuplet 2/3 {<af af,> <f f,>} |
  s8 af4 f'2. |
  r8 <f cf'>4 <cf' df f>4.~<cf df f>8 r r |
  \tieDown af2.~af4. |

  f8 ef f \tuplet 2/3 {ef df\>~} \tuplet 2/3 {df[ bf]\)} s8*0\! |
  r8 <f, bf>4~<f bf>2. |
  \tieUp r8 ef4 ~ \tuplet 2/3 {ef8 df8 ~} df4. |
  <<bf2. {s8 <f' bf>4~<f bf>2.}>> |
}
rhUp = \relative c' \rhUpRed 
rhDown = \relative c' \rhDownGreen 
lhUp = \relative c' \lhUpBlue
lhDown= \relative c' \lhDownGrey

\parallelMusic #'(rhUpRed rhDownGreen lhUpBlue lhDownGrey)
{
  
  \tempo"Tempo rubato" 
  \stemNeutral \tieNeutral
  \tuplet 2/3 {r8  <f bf f'>--(~} <f bf f'> <ef bf' ef>-- <ef bf' ef>-- 
  %{ %} <ef bf' ef>-- <df bf' df>-- <df bf' df>-- |
  s8*9 |
  \tieNeutral
  \tuplet 2/3 {r8\pp \clef treble <f gf bf>--~} <f gf bf> <ef gf bf>-- <ef gf bf>--
  %{ %}  <ef gf bf>-- <df gf bf>-- <df gf bf>-- |
  <ef ef,>2. s4. |

  <df bf' df>8-- <c gf' bf c>-- <c gf' bf c>-- 
  %{ %} \tuplet 2/3 {<c gf' bf c>-- <df bf' df>--} <bf gf' bf>4.--)|
  s8*9 |
  <df gf bf>8-- <c gf' bf>-- <c gf' bf>-- 
  %{ %} \tuplet 2/3 {<c gf' bf>-- <df gf bf>--} <bf df gf>4.--|
  s8*9 |

  \tuplet 2/3 {r8 <f' bf f'>--\(~} <f bf f'> <gf bf gf'>-- <f bf f'>--
  %{ %} <ef bf' ef>-- <f bf f'>-- <ef bf' ef>-- |
  \cl\stemUp bf2. s4. \cu\stemDown |
  \tuplet 2/3 {r8 \clef treble <f' gf bf>--~} <f gf bf> <gf bf ef>-- <f gf bf>--
  %{ %}  <ef gf bf>-- <f gf bf>-- <ef gf bf>-- |
  \clef bass <ef ef,>2. s4. |

  <df bf' df>8-- <ef bf' ef>-- <df bf' df>-- \tuplet2/3{
    <bf' c>-- \acciaccatura{\slurUp ef}<df, bf' df>--
  } <bf gf' bf>4.--\)~|
  s8*9 |
  <df gf bf>8-- <ef gf bf>-- <df gf bf>-- 
  %{ %} \tuplet 2/3 {<c gf' bf>-- <df gf bf>--} <bf ef gf>4.--|
  s8*9 |

  

  \tuplet 6/9 { <bf gf' bf>8[( <gf gf'> 
  %{ %} <af ef' af> <c c'> <bf gf' bf> <gf gf'>]) } |
  s8*9^\markup\italic"peu à peu,  cresc. et animé . . ." |
  r8*9/6 \stemDown \tuplet 6/9 {gf8[ af c bf gf] } |
  << { \clef bass <af af,>2. s4.}
  %{ %} {s4*9/6 \stemUp <c' ef>4*9/6 <ef gf>4*9/6 } >> |

  r8 <gf c ef gf>-- <gf c ef gf>-- 
  %{ %} <gf c ef gf>-- <gf c ef gf>-- <af c ef af>-- <gf c ef gf>4.-- |
  s8*9 |
  \stemUp r8 \stemNeutral <gf c ef>--_( <gf c ef>-- 
  %{ %} <gf c ef>-- <gf c ef>-- <af c ef>-- <gf c ef>4.--) |
  \stemDown <bff, bff,>2. s4. |

  \stemUp 
  r8*9/6 \tuplet 6/9 {<gf gf'>8[( <af af'> <df df'> <bf bf'> <gf gf'>]) } |
  s8*9/6 df''4. s8*9/6 gf4*9/6 |
  \stemUp r8*9/6 \stemDown \tuplet 6/9 {gf8[ af df bf gf] } |
  << { <bf bf,>2. s4.} 
  %{ %} {s8*9/6 \stemUp <bf' df>4. s8*9/6 <df gf>4*9/6 } >> |

  \stemNeutral
  r8 <gf bf ef gf>-- <gf bf ef gf>-- 
  %{ %} <gf bf ef gf>-- <gf bf ef gf>-- <af c f af>-- <gf bf ef gf>4.-- |
  s8*9 |
  \stemUp r8 \stemNeutral <gf bf ef>--_( <gf bf ef>-- 
  %{ %} <gf bf ef>-- <gf bf ef>-- <af c f>-- <gf bf ef>4.--) |
  \stemDown <af, af,>2. s4. |

  \stemUp 
  r8*9/6 \tuplet 6/9 {<gf gf'>8[( <af af'> <ef' ef'> <df df'> <bf bf'>]) } |
  s8*9/6 <bf, df>4.*9/6 <gf' bf>4*9/6 |
  \stemUp r8*9/6 \stemDown \tuplet 6/9 {gf8[ af ef' df bf] } |
  << { <df df,>2. s4.} 
  %{ %} {s8*9/6 \stemUp <bf' df>4.*9/6 <gf' bf>4*9/6 } >> |

  \stemNeutral
  r8 <bf gf' bf>-- <bf gf' bf>-- <bf gf' bf>-- <bf gf' bf>--
  %{ %} <c af' c>-- <bf gf' bf>-- <df bf' df>-- <ef bf' ef>-- |
  s8*9 |
  \stemUp r8 \clef treble <bf df gf>--_( <bf df gf>-- <bf df gf>-- <bf df gf>--
  %{ %} <c ef af>-- <bf df gf>-- <df gf bf>-- <ef gf bf>--) |
  \stemDown <ef, ef,>2. s4. |

  \stemNeutral
  \ottava #1 <af df af'>2.--\arpeggio <af df af'>4.--\arpeggio |
  s8*9_\markup\whiteout\italic"diminuendo molto" |
  <f af df f>2.--\arpeggio <ff af bf df ff>4.--\arpeggio |
  s8*9 |

  <af df af'>2.--\arpeggio \ottava #0 <af, ef' af>4.--\arpeggio |
  s8*9 |
  <ef gf af df ef>2.--\arpeggio <af, ef' gf c>4.--\arpeggio |
  s8*9 |
  
}
rhUp = {\rhUp \relative c'' \rhUpRed}
rhDown = {\rhDown \relative c \rhDownGreen}
lhUp = {\lhUp \relative c' \lhUpBlue }
lhDown= {\lhDown \relative c, \lhDownGrey }

\parallelMusic #'(rhUpRed rhDownGreen lhUpBlue lhDownGrey)
{
  
  \pageBreak \tempo"a Tempo 1º" \newSpacingSection
  \stemNeutral
  r4._\markup\dynamic"ppp" \ottava #1 <f af>4.\( f4. ~ |
  \stemDown \tieDown s8*9 |
  \stemUp 
  f16_\( af c f af c \cu\hideNotes af'4.\) \unHideNotes\cl r4. |
  f2._- f4._- |

  f8 <c ef> <df f> <c ef>2.\) ~ |
  s8*9 |
  f,,16( a c ef f a) r4.  r4.|
  f2._- f4._- |

  \stemUp
  <c ef>8\( <bf df> <c ef> \tuplet 2/3 {<bf df> <df f>~} \tuplet 2/3 {<df f> <bf df>~} |
  s4.  bf'2._~ |
  f,16( af bf df f af) r4.  r4.|
  f2._- f4._- |

  \tieUp <bf df>8 <af c> <bf df> <af c>2.\) |
  bf8 s1 |
  ef,16( gf af c ef gf) r4.  r4.|
  ef2._- ef4._- |

  

  \ottava #0
  r8 <gf bf>\( <af c> bf ef bf af bf af ~ |
  s4. gf f ~ |
  df,16 ef gf bf df ef r4. <c, ef f af c>4.\arpeggio |
  \slurDown df2.( c4.) |

  af8 <ef gf> <f af> <ef gf>4. <f a,>\) ~ |
  f8 s1 |
  \clef bass
  c,16 gf' bf c ef gf bf4. <c, ef> |
  c,2.( f4.) |

  f8\( <df f> <ef gf> f bf f ef f ef ~ |
  s4. df df |
  \clef treble
  af16 bf df f af bf r4. <gf, bf df ef>4.\arpeggio |
  af2.( gf4.) |

  ef8 <bf df> <c ef> <bf df>4. <af c>4. |
  s8*9 |
  f16( af bf df f af) r4. \clef bass <gf, c>4. |
  f2. \tuplet 2/3{ef8 af,} |

  

  \ottava #0
  r8 <f, af>4 \stemNeutral <f'' af>4. <df f>\) ~ |
  s8*9 |
  \stemNeutral\tieUp \once\override Beam.positions = #'(3 . 3.5)
  <df, af'>8[ \cu <f' af> \cl \clef treble <f' af>]~<f af>2. |
  s4. cf'2._> |

  \stemUp <df f>8( ef f ef2.) ~ |
  r8 <gf, bf>4~<gf bf>2. |
  \clef bass \stemUp r8 <df, gf bf df>4 ~ <df gf bf df>2. |
  <gf, df'>2. s4. |

  ef8( <df df,> <ef ef,> <af f af,>4. <f df f,>) ~|
  r8 af4 s2. |
  \slurUp r8 <f af>4 <df' f>4. df |
  << {af2. s4.} {s4. cf'2.} >> |

  f8( ef f ef4. df)  |
  r8 <f bf>4~<f bf>2. |
  r8 ef4~ef4. df4. |
  << {bf,2. s4.} {s8 <f' bf>4~<f bf>2.} >> |

  r8 df,( ef <f bf>4. <f df af>4.) |
  \slurDown s8 af,4( df4.) s |
  s8*9 |
  f,2.~f4. |

  r8 gf( af <bf df>4. <bf gf df>4.) |
  s8 <df bf>4( gf4.) s |
  s8*9 |
  ef2.*1/2 ef'4.^( ef') |

  r8 bf( c <c f>4. <af gf c,>4.) |
  s8 <gf c,>4( af4.) s |
  \tuplet 2/3 {af,8\( ef'8}\clef treble \stemNeutral af''4. \clef bass af,,\) |
  af,,2. s4. |

}
rhUp = {\rhUp \relative c''' \rhUpRed}
rhDown = {\rhDown \relative c'' \rhDownGreen}
lhUp = {\lhUp \relative c' \lhUpBlue }
lhDown= {\lhDown \relative c' \lhDownGrey }

\parallelMusic #'(rhUpRed rhDownGreen lhUpBlue lhDownGrey)
{
  
  r4\ppp^\markup\italic"morendo jusqu'à la fin" s8 r4 s8 r4 s8 |
  s8*9 |
  \slurDown\phrasingSlurDown\stemNeutral
  df16\( af' df f\cu af df\)\cl f,,\( c' f\cu af c f\)\cl df,,\( af' df f\cu af df\)\cl |
  df4. f df |

  r4 s8 cf4.( df) |
  s4 s8 af4. ff |
  f,,16\( c'f \cu af c f\)\cl\stemUp af,,\(ff' af cf ff gf af4.\) |
  f4. af2. |

  r4 s8 r4 s8 r4 s8 |
  s8*9 |
  \stemNeutral
  df,,16\( af' df f\cu af df\)\cl f,,\( c' f\cu af c f\)\cl df,,\( af' df f\cu af df\)\cl |
  df4. f df |

  r4 s8 \ottava #1 cf'4.( df) |
  s4 s8 af'2. |
  f,,16\( c' f\cu af c f\)\cl\stemUp\clef treble af,,\(cf ff af cf ff~ff4.\) |
  f4. af2. |

  cf4.( df ff) |
  af2. s4. |
  af,,16\( cf ff af cf ff~ff4.\) \clef bass af,,,4. |
  af2. s4. |

  s8*9 |
  \tieNeutral <f' af>2. ~ <f af>4. |
  df,16\( af' df f! af df \clef treble f8 af df f af df\) |
  df,,2. s4. |
  s8*9 |
  <af, df f af>2.\arpeggio r4. |
  <df,, af'df f>2.\arpeggio r4. |
  s8*9 |

}
rhUp = {\rhUp \relative c'' \rhUpRed}
rhDown = {\rhDown \relative c'' \rhDownGreen}
lhUp = {\lhUp \relative c, \lhUpBlue }
lhDown= {\lhDown \relative c, \lhDownGrey }


start = { \key df \major \time 9/8 }
rightHand = << { \start \rhUp } \new Voice { \start \rhDown } >>
leftHand = << { \start \lhUp } \new Voice { \start \lhDown } >>
staves = \new PianoStaff << \new Staff = "upper" << \start \new Voice \rhUp \new Voice \rhDown >> \new Staff = "lower" << \start \new Voice \lhUp \new Voice { \lhDown \bar "|." } >> >>
file = "clair-de-lune"
staffsize = 18
pages = 4
\include "../page.ily"
