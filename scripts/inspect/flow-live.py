import sys
s = open(sys.argv[1] + '/library/index.html').read()
print('Paragraph button live:', 'data-v="flow">Paragraph' in s, '| pop-up code live:', 'function openNoteDialog' in s, '| lead-dash:', 'lead-dash' in s)
