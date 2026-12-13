import sys; sys.path.insert(0,'/home/claude/outpar'); from common import O
P=lambda ref,q,s:[('Parallel: ',False),(ref,True),(' — “'+q+'” '+s,False)]
SPEC=[
('append',292,O('Meforshei HaShas','Rashi, Megillah 14a','“We are still servants of Achashverosh” — for they were redeemed only from death.','Rashi defines Rava’s answer exactly as Rav Tzadok builds on it: Purim saved them while they stayed under the king, unlike Nissan, which took them out to freedom.')),
('append',292,P('Machshavos Charutz 4:2','The redemption of this month was not a complete redemption like that of Nissan, for “we are still servants of Achashverosh”; rather, Hashem showed us that even in our servitude He did not forsake us.','Rav Tzadok elsewhere draws the same contrast between the redemptions of Nissan and Adar.')),
('append',292,P('Tiferes Yosef, Talmud Anthology, Pesachim 8','In the exile of Egypt Israel was sunk together with its very mind, and Hashem took us out to eternal freedom … in the days of Achashverosh the mind was not in exile, only the body, and from bodily exile we have not yet been fully delivered.','The Radziner (the Tiferes Yosef) explains Rava’s answer with the same two kinds of redemption, though he puts the difference in mind and body.')),
]
