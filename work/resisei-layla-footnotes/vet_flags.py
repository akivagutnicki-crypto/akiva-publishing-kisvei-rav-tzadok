import json,re,sys
HE='א-ת'; NIK='֑-ׇ'
strip=lambda s:re.sub('[֑-ׇ]','',s)
L=json.load(open(sys.argv[1]))
for x in L:
    pre,post=x['pre'],x['post']; fl=[]
    if re.search(f'[{HE}{NIK}]$',pre) and re.match(f'[{HE}]',post): fl.append('MIDWORD')
    # in english segment: since the last hebrew letter there is latin text
    tail=re.split(f'[{HE}]',pre)[-1]
    if re.search('[A-Za-z]{2}',tail): fl.append('ENGLISH')
    if re.match(r'\s*\((?=[^)]*['+HE+'])',post): fl.append('BEFORE-CITE')
    if re.match(r'\s*[א-ת]',post) and not fl: pass
    if fl: print(x['n'],x['sim'],x['id'],fl,'|',strip(pre[-50:]),'‹›',strip(post[:22]),'::',x['note'][:70])
