KEY='ih'; HEB='אגרת הקודש'; ENG='Iggeres HaKodesh'; ENG_LINES=['Iggeres HaKodesh','The Holy Epistle']
DESC='This volume presents Iggeres HaKodesh, the letter Rav Tzadok HaKohen of Lublin wrote in 5624 (1864) to a friend of his youth living in Manchester, in bilingual interlinear form. The vocalized Hebrew is followed phrase by phrase by its English translation, with source notes in English.'
def ROLE(s,t,i):
    if s=='Title': return 'work'
    if i in (1,2): return 'skip'
    return 'body'
INSERT={3:'The Copyist’s Introduction',5:'Greeting to Rabbi Asher in Manchester',7:'Concern from Afar',9:'An Old Chronogram: “Dwell in the Land”',10:'The Obligation to Leave a Land Poor in Torah',13:'The Rambam’s Counsel on Choosing a Place',14:'Choosing the Holy Land',15:'Do Not Delay the Mitzvah'}
