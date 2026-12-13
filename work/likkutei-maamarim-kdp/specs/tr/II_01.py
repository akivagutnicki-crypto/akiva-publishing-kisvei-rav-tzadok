D=': '
B35='It is written, “The earth and its fullness are Hashem’s” (Tehillim 24:1), and it is written, “The earth He gave to the children of man” (Tehillim 115:16). There is no contradiction: the first is before a blessing, the second after a blessing.'
T115='“The heavens are heavens of Hashem, but the earth He gave to the children of man.”'
S89='In the future the Holy One will say to Avraham and to Yaakov, Your children have sinned, and they will answer, Let them be wiped out for the sanctification of Your Name. Yitzchak will plead: Subtract the years of youth, the nights, prayer and eating — some twelve and a half years remain; if You bear them all, good; if not, half on me and half on You.'
D9='“Remember, do not forget, how you angered Hashem your God in the wilderness; from the day you left the land of Egypt until you came to this place, you have been rebellious with Hashem.”'
Y23='“Is not My word like fire, says Hashem, and like a hammer that shatters rock?”'
BB10='One who says: This sela is for charity so that my son will live, or so that I will merit the World to Come — he is a complete tzaddik.'
B20='The ministering angels said before the Holy One: It is written of You, “who does not show favor” (Devarim 10:17) — yet You show favor to Israel! He answered: How shall I not favor them? I wrote, “You shall eat and be satisfied and bless” (Devarim 8:10), and they are particular to bless even over an olive’s bulk or an egg’s bulk.'
B54='One must bless over the bad just as one blesses over the good, as it says, “You shall love Hashem your God… with all your might” — with every measure He measures out to you.'
C9='Poverty befits Israel like a red harness on a white horse.'
V2='“When a person (nefesh) brings a meal offering to Hashem, his offering shall be of fine flour.” Rashi: who usually brings a meal offering? A poor man. The Holy One says: I count it as if he offered his very soul (nafsho).'
R24='The branches of the Menorah were made of iron spits covered with tin; when they grew richer they made them of silver; when richer still, of gold.'
S63='“Length of days is in its right hand; in its left are riches and honor” (Mishlei 3:16): for those who go to its right — length of days; for those who go to its left — riches and honor.'
S30='“When you take the census of the children of Israel by their numbers, each shall give a ransom for his soul (kofer nafsho) to Hashem when they are counted, so that there be no plague among them when they are counted.”'
S15_22='“Shmuel said: Does Hashem delight in burnt offerings and sacrifices as in obeying the voice of Hashem? Behold, to obey is better than sacrifice, to listen than the fat of rams.”'
T9='When Israel left Egypt the nations feared to fight them, until Amalek came and cooled them: like a boiling bath no one could enter, until one jumped in — he was scalded, but he cooled it for the others.'
SH105='Today the evil inclination says to a person, Do this; tomorrow, Do that; until it says, Go and worship idols — and he goes and worships.'
def two(a,b,sw,lab,body): return [('fnpara_set',a,sw,lab,D+body),('fnpara_set',b,sw,lab,D+body)]
EDITS=[]
EDITS+=two(2,91,'Berakhot 35a:3: “The G','Berachos 35a',B35)
EDITS+=two(3,92,'Psalms 115:16: ‘The he','Tehillim 115:16',T115)
EDITS+=[('fnpara_set',126,'Psalms 115:16: ‘The he','Tehillim 115:16',D+T115)]
EDITS+=two(4,93,'Shabbat 89b:5: “And fu','Shabbos 89b',S89)
EDITS+=two(7,96,'Deuteronomy 9:7: ‘Reme','Devarim 9:7',D9)
EDITS+=two(8,97,'Jeremiah 23:29: ‘Behol','Yirmiyahu 23:29',Y23)
EDITS+=two(11,100,'Bava Batra 10b: ‘The G','Bava Basra 10b',BB10)
EDITS+=two(12,101,'Rosh Hashanah 4a: ‘The','Rosh Hashanah 4a',BB10+' (There the Gemara distinguishes: this holds for Israel, but of a gentile it is counted otherwise.)')
EDITS+=two(13,102,'Berakhot 20b:15: “Afte','Berachos 20b',B20)
EDITS+=two(15,104,'Berakhot 54a:6: “The m','Mishnah Berachos 9:5 (54a)',B54)
EDITS+=two(16,105,'Chagigah 9b:12: “The G','Chagigah 9b',C9)
EDITS+=two(18,107,'Leviticus 2:1: ‘When a','Vayikra 2:1, with Rashi',V2)
EDITS+=two(21,110,'Rosh Hashanah 24b: ‘Th','Rosh Hashanah 24b',R24)
EDITS+=two(25,114,'Shabbat 63a:17: “Rabbi','Shabbos 63a',S63)
EDITS+=[('fnpara_set',84,'Exodus 30:12: ‘When yo','Shemos 30:12',D+S30),
('fnpara_set',122,'Zohar, Terumah 35:406-','Zohar II 148b',D+'The passage cited here: the other side is “like a monkey that follows a man.”'),
('fnpara_set',130,'Berakhot 10a:29: “Isai','Berachos 10a',D+'Yeshayahu said to Chizkiyahu: Why do you involve yourself with the secrets of the Merciful One? Do what you are commanded, and let the Holy One do what pleases Him.'),
('fnpara_set',132,'Yevamot 62b: ‘The Gema','Yevamos 62b',D+'Rabbi Yehoshua says: If a man married in his youth, let him marry again in his old age; if he had children in his youth, let him have children in his old age, as it says, “In the morning sow your seed, and in the evening do not rest your hand” (Koheles 11:6).'),
('fnpara_set',135,'Midrash Tanchuma, Ki T','Midrash Tanchuma, Ki Seitzei 9',D+'“Shmuel cut Agag to pieces (vayeshasef)” (Shmuel I 15:33) — he castrated him.'),
('fnpara_set',136,'I Samuel 15:33: ‘Samue','Shmuel I 15:33',D+'“Shmuel said: As your sword bereaved women, so shall your mother be bereaved among women; and Shmuel cut Agag to pieces before Hashem in Gilgal.”'),
('fnpara_set',138,'Shabbat 110b:6: “The G','Shabbos 110b',D+'“And in your land you shall not do so” (Vayikra 22:24) — with anything that is in your land (castration is forbidden).'),
('fnpara_set',140,'Proverbs 3:7: ‘Do not ','Mishlei 3:7',D+'“Do not be wise in your own eyes; fear Hashem and turn from evil.”'),
('fnpara_set',142,'I Samuel 15:15: ‘Saul ','Shmuel I 15:15',D+'“Shaul said: They brought them from Amalek, for the people spared the best of the sheep and cattle to sacrifice to Hashem your God; and the rest we destroyed.”'),
('fnpara_set',143,'I Samuel 15:22: ‘But S','Shmuel I 15:22',D+S15_22),
('fnpara_set',155,'I Samuel 15:22: ‘But S','Shmuel I 15:22',D+S15_22),
('fnpara_set',146,'Deuteronomy 18:13: ‘Yo','Devarim 18:13',D+'“You shall be wholehearted (tamim) with Hashem your God.”'),
('fnpara_set',147,'Deuteronomy 18:15: ‘Fr','Devarim 18:15',D+'“A prophet from your midst, from your brothers, like me, Hashem your God will raise up for you; to him you shall listen.”'),
('fnpara_set',151,'I Kings 13:18: ‘I am a','Melachim I 13:18',D+'“He said to him: I too am a prophet like you, and an angel spoke to me by the word of Hashem, saying: Bring him back with you to your house, that he may eat bread and drink water. He lied to him.”'),
('fnpara_set',152,'II Kings 5:20: ‘Gehazi','Melachim II 5:20',D+'“Gechazi, the servant of Elisha the man of God, said: My master has spared Naaman this Aramean, not taking from his hand what he brought; as Hashem lives, I will run after him and take something (me’umah) from him.”'),
('fnpara_set',153,'Psalms 119:126: ‘It is','Tehillim 119:126',D+'“It is a time to act for Hashem; they have voided Your Torah.”'),
('fnpara_set',156,'Chullin 133a:12: “Rav ','Chullin 133a',D+'Rava had his attendant acquire the priestly gifts for him and ate them; Rav Safra did not. In a dream a rebuking verse was read to Rav Safra; Rav Yosef explained that it was aimed at Rava, who was under rebuke from Heaven at the time.'),
('fnpara_set',157,'Taanit 24b: ‘Rav Yosef','Taanis 24b',D+'Rava decreed a fast and prayed, and rain came in abundance. His father appeared to him in a dream and said: Is there anyone who troubles Heaven so much? Change your sleeping place. In the morning he found his bed slashed with knives.'),
('fnpara_set',158,'Taanit 23a:4: “The mis','Taanis 23a',D+'Shimon ben Shetach sent to Choni HaMe’agel: Were you not Choni I would decree a ban on you; but what can I do, for you act petulantly before the Omnipresent and He does your will, like a son who acts petulantly before his father.'),
('fnpara_set',160,'Shabbat 105b:8: “The G','Shabbos 105b',D+SH105),
('fnpara_set',162,'Midrash Tanchuma, Ki T','Midrash Tanchuma, Ki Seitzei 9',D+T9),
('fnpara_set',164,'Sanhedrin 90a:19: “Thi','Mishnah Sanhedrin 10:2 (90a)',D+'Three kings and four commoners have no share in the World to Come: the commoners are Bilaam, Doeg, Achitofel and Gechazi.'),
]
