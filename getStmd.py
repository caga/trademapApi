#!venv/bin/python3

## 

import requests
import sys
import datetime as dt
import cnlook as lu
from cnlook import iso3ToName
import asyncio
from googletrans import Translator
from helperFunctions import IdGenerator
from helperFunctions import FileHeader
from helperFunctions import human_format
from helperFunctions import writeMdReport
from helperFunctions import convertMdAndOpenDoc
from helperFunctions import writeOdtReport
from helperFunctions import openOdtReport
from helperFunctions import getArgument
from bs4 import BeautifulSoup 
from py_markdown_table.markdown_table import markdown_table as md_table

## 

mdReportsDirectory = "tradeReports/mdReports/singleReports"
docReportsDirectory = "tradeReports/docReports/singleReports"

## 

async def translate_text(s:str, dest='tr'):
    async with Translator() as translator:
        result = await translator.translate(s,dest=dest)
        return(result)

##

def getProductSoup(country = 'TUR', impex = '1'):
    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
    countryIso3166Code = lu.iso3ToNumeric(country)
    if countryIso3166Code == 1:
        print("Country not Found")
        return 1
    if impex !='1' and impex !='2':
        print("Wrong impex value! Should be 1 or 2 as string")
        return 1
    url=f"https://www.trademap.org/Product_SelCountry_TS.aspx?nvpm=1%7c{countryIso3166Code}%7c%7c%7c%7cTOTAL%7c%7c%7c2%7c1%7c1%7c{impex}%7c2%7c1%7c1%7c1%7c%7c1"
    print("Connecting to trademap.org")
    response = requests.get(url, headers=headers)
    print("Got the soup, Now parsing it!!!")
    soup = BeautifulSoup(response.text, 'html.parser')
    return soup

##

def extractProductData(soup: BeautifulSoup):
    dataSoup = soup.find_all('td', class_='tabContent')
    headers=[th.text for th in dataSoup[0].find_all('th')]
    th1 = headers[1] #"Code"
    th2 = headers[2] #"Product Label"
    year = headers[-1].split()[-1]
    th1 = "HS Kodu"
    th2 = "Ürün"
    th3 = f"Değer({year})"
    th4 = f"% Oran"
    rows = dataSoup[0].find_all('tr')
    rows = rows[3:]
    rowCol = rows[0].find_all('td')
    total = rowCol[7].text.split()[0]
    total = int(total.replace(',',''))*1000
    rows = rows[1:6]
    itemd = {}
    data = []
    for row in rows:
        rowCol = row.find_all('td')
        itemd[th1] = rowCol[1].text.split()[0]
        itemd[th2] = rowCol[2].text
        translatedLabel=asyncio.run(translate_text(itemd[th2]))
        itemd[th2] = translatedLabel.text
        itemd[th3] = int(rowCol[7].text.split()[0].replace(',',''))*1000
        itemd[th4] = f"{round(itemd[th3]/total*100,1):.1f}"
        itemd[th3] = human_format(itemd[th3])
        data.append(itemd.copy())
    total = human_format(total)
    return total, year, data

##

def getCountrySoup(country = 'TUR', impex = '1'):
    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
    countryIso3166Code = lu.iso3ToNumeric(country)
    if countryIso3166Code == 1:
        print("Country not Found")
        return 1
    if impex !='1' and impex !='2':
        print("Wrong impex value! Should be 1 or 2 as string")
        return 1
    url=f"https://www.trademap.org/Country_SelProductCountry_TS.aspx?nvpm=1%7c{countryIso3166Code}%7c%7c%7c%7cTOTAL%7c%7c%7c2%7c1%7c1%7c{impex}%7c2%7c1%7c2%7c1%7c1%7c1"
    print("Connecting to trademap.org")
    response = requests.get(url, headers=headers)
    print("Got the soup, Now parsing it!!!")
    soup = BeautifulSoup(response.text, 'html.parser')
    return soup

## 

def extractCountryData(soup: BeautifulSoup):
    dataSoup = soup.find_all('table', id='ctl00_PageContent_MyGridView1')
    headers=[th.text for th in dataSoup[0].find_all('th')]
    th1 = headers[1] #"İmporters/Exporters"
    year = headers[-1].split()[-1]
    th1 = "Ülke"
    th2 = f"Değer({year})"
    th3 = f"% Oran"
    rows = dataSoup[0].find_all('tr')
    rows = rows[3:]
    rowCol = rows[0].find_all('td')
    total = rowCol[-1].text.split()[0]
    total = int(total.replace(',',''))*1000
    rows = rows[1:6]
    itemd = {}
    data = []
    for row in rows:
        rowCol = row.find_all('td')
        itemd[th1] = rowCol[1].text.replace('\n','')
        itemd[th2] = int(rowCol[6].text.split()[0].replace(',',''))*1000
        itemd[th3] = f"{round(itemd[th2]/total*100,1):.1f}"
        itemd[th2] = human_format(itemd[th2])
        data.append(itemd.copy())
    total = human_format(total)
    return total, year, data

##

#pimsoup = getProductSoup('TUR','1')
#pimtotal,pimyear,pimdata = extractProductData(pimsoup)

#pexsoup = getProductSoup('TUR','2')
#pextotal,pexyear,pexdata = extractProductData(exsoup)

#cexsoup = getCountrySoup('TUR','2')  
#cextotal,cexyear,cexdata = extractCountryData(cexsoup)

#cimsoup = getCountrySoup('TUR','1')
#cimtotal,cimyear,cimdata = extractCountryData(cimsoup)

##

def Table(caption: str,data: list):
    tableBody= md_table(data).set_params(padding_width=2, padding_weight="right",row_sep='always').get_markdown().replace('```','')
    tableCaption=f"\n:{caption}"
    return tableBody+tableCaption

##

def getAllData(country: str):
    pimsoup = getProductSoup(f"{country}",'1')
    pimtotal,pimyear,pimdata = extractProductData(pimsoup)
    pexsoup = getProductSoup(f"{country}",'2')
    pextotal,pexyear,pexdata = extractProductData(pexsoup)
    cexsoup = getCountrySoup(f"{country}",'2')  
    cextotal,cexyear,cexdata = extractCountryData(cexsoup)
    cimsoup = getCountrySoup(f"{country}",'1')
    cimtotal,cimyear,cimdata = extractCountryData(cimsoup)
    year = cimyear
    importVal=cimtotal
    exportVal=pextotal
    importPartners=cimdata
    exportPartners=cexdata
    importProducts=pimdata
    exportProducts=pexdata
    country = iso3ToName(country)
    imEx=[{f"İthalat({cimyear})": importVal,f"İhracat({cexyear})":exportVal}]
    return country, imEx, importPartners, exportPartners, importProducts, exportProducts

##

def mdReport(country):
    countryName, impEx, importPartners, exportPartners, importProducts, \
            exportProducts = getAllData(country)
    title = f"{countryName} Dış Ticaret Raporu"
    author = 'Ülke Yönetim Sistemi'
    fileheader = FileHeader(title,author)
    imExTable = Table("Toplam İthalat ve İhracat",impEx)
    imPartTable = Table("İlk Beş İthalat Ortakları", importPartners)
    exPartTable = Table("İlk Beş İhracat Ortakları", exportPartners)
    imProTable = Table("İlk Beş İthal Ürünleri", importProducts)
    exProTable = Table("İlk Beş İhraç Ürünleri", exportProducts)
    Sep ="\n\n"
    kaynak = f"\n\n Kaynak: Trademap \n"
    ReportString = fileheader +Sep+ imExTable +Sep+imPartTable +Sep+ \
            exPartTable + Sep+ imProTable + Sep+ exProTable + kaynak
    return ReportString

def main(country='TUR'):
    if __name__=="__main__":
        country=getArgument()
    countryName = iso3ToName(country)
    mdrep = mdReport(country)
    #mdrep=f"{countryName} Deneme"
    mdfile = f"{mdReportsDirectory}/{countryName}_TradeReport.md".replace(' ','')
    writeMdReport(mdfile,mdrep)
    odtfile = f"{docReportsDirectory}/{countryName}_TradeReport.odt".replace(' ','')
    writeOdtReport(mdfile,odtfile)
    print(f"{odtfile} is written")
    openOdtReport(odtfile)
    return 0

if __name__=="__main__":
    main()
