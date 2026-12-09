import pymupdf as fitz, sys
src, out, old_pages, new_pages, kind = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
BG = (83/255, 57/255, 64/255)
s = fitz.open(src); W, H = s[0].rect.width, s[0].rect.height
sp_old = (old_pages * 0.0025 + (0.189 if kind == 'hc' else 0)) * 72
sp_new = (new_pages * 0.0025 + (0.189 if kind == 'hc' else 0)) * 72
d = sp_new - sp_old; L = W / 2 - sp_old / 2
o = fitz.open(); pg = o.new_page(width=W + d, height=H)
pg.draw_rect(pg.rect, color=None, fill=BG)
pg.show_pdf_page(fitz.Rect(0, 0, L, H), s, 0, clip=fitz.Rect(0, 0, L, H))
pg.show_pdf_page(fitz.Rect(L + d / 2, 0, L + d / 2 + sp_old, H), s, 0, clip=fitz.Rect(L, 0, L + sp_old, H))
pg.show_pdf_page(fitz.Rect(L + sp_old + d, 0, W + d, H), s, 0, clip=fitz.Rect(L + sp_old, 0, W, H))
pg.draw_rect(fitz.Rect(W + d - 3, 0, W + d, H), color=None, fill=BG)      # the white sliver on the right edge
o.save(out, garbage=3, deflate=True)
print(out, round((W + d) / 72, 4), 'x', round(H / 72, 4), 'in; spine', round(sp_new / 72, 4))
