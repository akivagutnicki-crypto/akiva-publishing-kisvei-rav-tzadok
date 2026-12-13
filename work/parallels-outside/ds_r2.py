import sys; sys.path.insert(0,'/home/claude/outpar'); from common import O
P=lambda ref,q,s:[('Parallel: ',False),(ref,True),(' — “'+q+'” '+s,False)]
SPEC=[
('append',132,O('Chassidus','Shem MiShmuel, Purim','According to the Midrash, wherever the Megillah says simply “the king,” at times it means the King of the world and at times Achashverosh: “the king was very angry” — the King of the world, and from His anger Achashverosh’s fury burned.','The Sochatchover reads both kings in one verse, the way Rav Tzadok reads the hidden King behind the visible one.')),
('append',146,P('Pri Tzaddik, Fifteenth of Av 3:1','“The people walking in darkness” — these are the masters of Talmud, to light up the darkness of the evil inclination.','Rav Tzadok ties the same Tanchuma to the growth of the Oral Torah in the night of exile.')),
('append',230,O('Chassidus','Tanya, Shaar HaYichud VehaEmunah ch. 6','“Take to your heart that Hashem is Elokim”: these two Names are truly one; even the Name Elokim that contracts and conceals the light is chesed like the Name Havayah.','The Alter Rebbe explains the same verse the Zohar counts as the fourth mitzvah.')),
]
