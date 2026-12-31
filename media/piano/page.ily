% The page of the book on the piano, 22.65 x 30 cm. Every song file sets song, subsong, composer, rightHand, leftHand, and staves, and then includes this one.
% One MIDI file per hand comes out as well, from which make.py takes the notes. So the page, the sound, the keys, and the hands cannot disagree.
#(set-global-staff-size staffsize)
#(ly:set-option 'midi-extension "midi")
\paper {
  #(set-paper-size '(cons (* 226.5 mm) (* 300 mm)))
  top-margin = 15\mm bottom-margin = 13\mm left-margin = 17\mm right-margin = 17\mm indent = 0
  page-count = #pages ragged-last-bottom = ##f print-page-number = ##f
  bookTitleMarkup = \markup \column { \fill-line { \abs-fontsize #21 \fromproperty #'header:title } \vspace #0.35 \fill-line { \abs-fontsize #12 \fromproperty #'header:subtitle } \fill-line { \null \abs-fontsize #11 \fromproperty #'header:composer } \vspace #0.4 }
  scoreTitleMarkup = ##f
}
\layout { \context { \Score \omit BarNumber } }
\book {
  \bookOutputName #file
  \header { title = \song subtitle = \subsong composer = \composer tagline = ##f }
  \score { \staves \layout { } }
}
\book { \bookOutputName #(string-append file "-right") \score { \unfoldRepeats << \new Staff = "upper" { \rightHand } \new Staff = "lower" { s1*0 } >> \midi { \context { \Voice \remove "Dynamic_performer" } } } }
\book { \bookOutputName #(string-append file "-left") \score { \unfoldRepeats << \new Staff = "upper" { s1*0 } \new Staff = "lower" { \leftHand } >> \midi { \context { \Voice \remove "Dynamic_performer" } } } }
