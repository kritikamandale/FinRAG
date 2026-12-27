"""Verify ledger values against their source PDF pages via an independent reader."""
from collections import defaultdict
import re
import pypdfium2 as pdf
from finrag.paints import BASE,ROOT,URLS,read,save
from finrag.research import source

def audit():
    issues=[]
    count=0
    for key in sorted(URLS):
        grouped=defaultdict(list)
        for row in read(BASE/'facts'/f'{key}.json'):grouped[row['page']].append(row)
        with pdf.PdfDocument(source(key)) as doc:
            for number,rows in grouped.items():
                page=doc[number-1]
                text=page.get_textpage()
                raw=text.get_text_bounded().replace(',','')
                text.close()
                page.close()
                for r in rows:
                    count+=1
                    if not re.search(r'(?<![\d.])'+re.escape(r['raw'].replace(',',''))+r'(?![\d.])',raw):
                        issues.append([key,number,r['basis'],r['metric'],r['raw']])
    save(ROOT/'evaluation/page_audit.json',dict(checked=count,issues=issues))
    print(count,len(issues),issues[:8])
if __name__=='__main__':audit()
