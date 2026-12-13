import sys; sys.path.insert(0,'/home/claude/outpar'); from common import O
P=lambda ref,q,s:[('Parallel: ',False),(ref,True),(' — “'+q+'” '+s,False)]
SPEC=[
('append',20,O('Meforshei Tanach','Rashi, Bereishis 39:6','Once he saw himself ruling, he began to eat and drink and curl his hair. The Holy One said: Your father mourns and you curl your hair — I will set the bear upon you.','Rashi brings the Midrash on “Yosef was handsome.”')),
('append',149,O('Meforshei Tanach','Rashi, Bereishis 26:34','Esav was compared to a pig: when the pig lies down it stretches out its hooves as if to say, “See, I am pure”; so these rob and plunder and present themselves as proper.','Rashi brings the Midrash at Esav’s marriage at forty, imitating his father.')),
('append',615,P('Pri Tzaddik, Va’eira 7:1','This speech was in exile in Egypt, for all words of Torah were in exile, the Oral Torah among them.','Rav Tzadok elsewhere reads the same Zohar as the exile of the Oral Torah.')),
]
