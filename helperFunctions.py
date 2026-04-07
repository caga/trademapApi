import datetime as dt
import cnlook as lu

def IdGenerator(): 
    time = dt.datetime.now()
    timestamp = time.timestamp()
    idno = int(timestamp)
    return idno

def FileHeader(title:str, author:str):
    time = dt.datetime.now()
    timestamp = time.timestamp()
    idno = IdGenerator()
    date = time.strftime('%d/%m/%Y')
    #bibfile = "reports/bibfiles/country.replace(' ','')+'.bib'"
    #bibfile = ""
    #title = f"Automatic Trade Report Between {country} and {partner}"
    headerString=f"""---
id: {idno}
date: {date}
author: {author}
title: {title}  
n_type: indicatorReport
citation-style: ieee-with-url.csl
colorlinks: true
keywords:
modify:
--- \n"""
    return headerString
