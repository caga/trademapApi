#!venv/bin/python3
import requests
import sys
import datetime as dt
import cnlook as lu
import asyncio
import os
from googletrans import Translator
from helperFunctions import IdGenerator
from helperFunctions import FileHeader
from bs4 import BeautifulSoup 
from py_markdown_table.markdown_table import markdown_table as md_table

mdReportsDirectory = "tradeReports/mdReports"
docReportsDirectory = "tradeReports/docReports"

# Country standart codes: iso3166-1
async def translate_text(s:str, dest='tr'):
    async with Translator() as translator:
        result = await translator.translate(s,dest=dest)
        return(result)

def connectAndGetSoup(country='TUR', partner='AUS', impex = '1'): 
    #impex , import 1; export 2
    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
    countryIso3166Code = lu.iso3ToNumeric(country)
    partnerIso3166Code = lu.iso3ToNumeric(partner)

    if countryIso3166Code == 1:
        print("Country not Found")
        return 1
    if partnerIso3166Code == 1:
        print("Partner Country not Found")
        return 1
    if impex !='1' and impex !='2':
        print("Wrong impex value! Should be 1 or 2 as string")
        return 1
    urlimport = f"https://www.trademap.org/Bilateral_TS.aspx?nvpm=1%7c{countryIso3166Code}%7c%7c{partnerIso3166Code}%7c%7cTOTAL%7c%7c%7c2%7c1%7c1%7c{impex}%7c2%7c1%7c1%7c1%7c%7c1"
    print("Connecting to trademap.org")
    response = requests.get(urlimport, headers=headers)
    print("Got the soup, Now parsing it!!!")
    soup = BeautifulSoup(response.text, 'html.parser')
    return soup

def extractDataFromSoup(soup: BeautifulSoup):
    data = []
    itemd = {} 
    table = soup.find('table', id="ctl00_PageContent_MyGridView1")
    figures=table.find_all('td', title='Direct Data')
#    figures=table.find_all(lambda tag: tag.name =='td' and tag.get('title') == 'Direct Data' or tag.get('title') == 'Mirror data')

    #table Headers
    tableHeaders = table.find_all('th')
    th1 = tableHeaders[1].text #Product Code
    th2 = tableHeaders[2].text #Product Label
    th3 = tableHeaders[3].text # 2 years before last data year - 2023
    th4 = tableHeaders[4].text # 1 year before last data year - 2024
    th5 = tableHeaders[5].text # last data year 2025

    rvalues = [figures[i] for i in range(len(figures)) if i%3 == 2]
    mvalues = [figures[i] for i in range(len(figures)) if i%3 == 1]
    lvalues = [figures[i] for i in range(len(figures)) if i%3 == 0]

    codesAndLabels=table.find_all('td', align = 'left')
    codes,labels=zip(*[(cl.text,codesAndLabels[i+1].text) for i,cl in enumerate(codesAndLabels) if i%2 == 0])

    flag = 2
    finalValues = rvalues
    th_data = tableHeaders[5].text

    if rvalues[0].text == '\xa0':
        if mvalues[0].text != '\xa0':
            flag = 1
            th_data = tableHeaders[4].text # 1 year befor last data year 2024
            finalValues= mvalues
        if mvalues[0].text == '\xa0':
            flag = 0
            th_data = tableHeaders[3].text # 2 years before last data year - 2023
            finalValues=lvalues
    if finalValues[0].text =='\xa0':
        return 'No Data'

    for i in range(len(codes)):
        itemd[th1] = codes[i].replace('\n','')
        #translatedLabel=asyncio.run(translate_text(labels[i]))
        #print(translatedLabel)
        itemd[th2] = labels[i]
        #itemd[th2] = translatedLabel.text
        itemd[th_data] = int(finalValues[i].text.replace(',',''))*1000
        data.append(itemd.copy())
    return data

def human_format(num):
    magnitude = 0
    while abs(num) >= 1000:
        magnitude += 1
        num /= 1000.0
    # add more suffixes if you need them
    return '%.3f%s' % (num, ['', 'K', 'M', 'B', 'T', 'P'][magnitude])
def extractAndSeperateDataForNproducts(soup: Beautifulsoup,n: int):
    data=extractDataFromSoup(soup)
    main = data[0]
    products = [product for product in data[1:n+1]]
    k1,k2,k3=products[0].keys()
    productsTranslated=[]
    for product in products:
        translatedLabel=asyncio.run(translate_text(product[k2]))
        print(translatedLabel)
        product[k2]=translatedLabel.text
    return main,products
def allReportData(impsoup: Beautifulsoup,expsoup: Beautifulsoup,n: int):
    impTotal,impProducts=extractAndSeperateDataForNproducts(impsoup,n)
    expTotal,expProducts=extractAndSeperateDataForNproducts(expsoup,n)
    return impTotal,expTotal,impProducts,expProducts


def mainTableBash(country: str, partner: str, impTotal:dict, expTotal:dict):
    lastkey=list(impTotal.keys())[-1]
    year=lastkey.split()[-1]
    impValue=impTotal[f"{lastkey}"]
    expValue=expTotal[f"{lastkey}"]
    tradeVolume=impValue+expValue

    impValue=human_format(impValue)
    expValue=human_format(expValue)
    tradeVolume = human_format(tradeVolume)

    countryName = lu.iso3ToName(country)
    partnerName = lu.iso3ToName(partner)

    outputString=f"""\n 
    Trade Values Between {countryName} and {partnerName} in {year}
    **************************************************************
    Import of {countryName} from {partnerName} ($): {impValue}
    Export of {countryName} to {partnerName} ($): {expValue}
    Total Trade Volume between {countryName} and {partnerName} ($): {tradeVolume}\n"""
    return outputString


def shellReport(country: str, partner: str,impsoup: Beautifulsoup,expsoup: Beautifulsoup,n: int):
    impTotal,expTotal,impProducts,expProducts=allReportData(impsoup,expsoup,n)
    #maintable=mainTableBash(country, partner, impTotal, expTotal)
    maintable=mainTableMd(country, partner, impTotal, expTotal)
    print(maintable)
    impexpFlag=0
    while impexpFlag<2:
        impex = '1' if impexpFlag == 0 else '2'
        Products = impProducts if impexpFlag == 0 else expProducts
        #productTable = productTableBash(country, partner, Products,impex)
        productTable = productTableMd(country, partner, Products,impex)
        impexpFlag = impexpFlag + 1
        print(productTable)
    return maintable + productTable

def productTableBash(country: str, partner: str, Products:list, impex = '1'):
    impexpString = "import" if impex == '1' else "export"
    k1,k2,k3= Products[0].keys()
    countryName = lu.iso3ToName(country)
    partnerName = lu.iso3ToName(partner)
    table=f"\nFirst 5 {impexpString}ed products from {partnerName}\n" + "*********************************************************************************\n"
    for i,Product in enumerate(Products):
        table=table + f"{i+1} - code:{Product[k1]} - {Product[k2]} - value: {human_format(Product[k3])}\n"
    return table
def mainTableMd(country: str, partner: str, impTotal:dict, expTotal:dict):
    lastkey=list(impTotal.keys())[-1]
    year=lastkey.split()[-1]
    impValue=impTotal[f"{lastkey}"]
    expValue=expTotal[f"{lastkey}"]
    tradeVolume=impValue+expValue

    impValue=human_format(impValue)
    expValue=human_format(expValue)
    tradeVolume = human_format(tradeVolume)

    countryName = lu.iso3ToName(country)
    partnerName = lu.iso3ToName(partner)
    mainDict= {'İthalat':impValue,'İhracat':expValue,'Hacim':tradeVolume}
    mainList = [mainDict]

    tableBody= md_table(mainList).set_params(row_sep='always').get_markdown().replace('```','')
    tableCaption=f"\n:{countryName} - {partnerName} Dış Ticaret Rakamları ({year}) \n\n\n"
    tableHeader=f"\n# {countryName} - {partnerName} Dış Ticaret Rakamları ({year}) \n\n\n"
    return "\n" + tableHeader + tableBody

def totalImpExpVal(impTotal:dict, expTotal:dict):
    lastkey=list(impTotal.keys())[-1]
    impValue=impTotal[f"{lastkey}"]
    expValue=expTotal[f"{lastkey}"]
    return impValue,expValue

def rename_keys(d, key_mapping):
    new_dic = {}
    for old_key, value in d.items():
        new_key = key_mapping.get(old_key) #'old_key' yoksa eskisini korumak için ikinci'ye old_key yazdım. Aslında çok da gerekli değil de belki...
        new_dic[new_key] = value
    return new_dic

def thirdKeyHumanReadable(Products: list[dict]):
    k1,k2,k3,k4 = Products[0].keys()
    for product in Products:
        product[k3] = human_format(product[k3])
    return Products

def tableHeadersTranslate(Data: list[dict]):
    k1,k2,k3 = Data[0].keys()
    year=k3.split()[-1]
    key_mapping = {k1:'HS Kodu',k2:'Ürün Tanımı',k3: f"Değer ({year})"}
    rData = []
    for data in Data:
        data = rename_keys(data, key_mapping)
        rData.append(data)
    return rData

def productTableMd(country: str, partner: str, Products:list, impex = '1', totalValue = 1):
    impexpString = "ithal" if impex == '1' else "ihraç"
    k1,k2,k3= Products[0].keys()
    year=k3.split()[-1]
    countryName = lu.iso3ToName(country)
    partnerName = lu.iso3ToName(partner)
    Products = tableHeadersTranslate(Products)
    k1,k2,k3= Products[0].keys()
    k4='% Oran'
    for product in Products:
        product[k4]= f"{round(product[k3]/totalValue*100,1):.1f}"
    Products = thirdKeyHumanReadable(Products)
        #translatedLabel=asyncio.run(translate_text(labels[i]))
        #print(translatedLabel)
    tableBody= md_table(Products).set_params(padding_width=2, padding_weight="right",multiline={k1: 5, k2: 35, k3: 10,k4:10},row_sep='always').get_markdown().replace('```','')
    tableCaption=f"\n:{countryName} - {partnerName} {impexpString} edilen ilk 5 ürün\n\n\n"
    tableHeader = f"\n# {countryName} - {partnerName} {impexpString} edilen ilk 5 ürün\n\n\n"
    return tableHeader + tableBody

def mdReport(country: str, partner: str,impsoup: Beautifulsoup,expsoup: Beautifulsoup,n):
    impTotal,expTotal,impProducts,expProducts=allReportData(impsoup,expsoup,n)
    k1,k2,k3=impTotal.keys()
    N_impTotal=impTotal[k3]
    N_expTotal=expTotal[k3]
    maintable = mainTableMd(country, partner, impTotal, expTotal)
    impexpFlag=0
    countryName=lu.iso3ToName(country)
    partnerName=lu.iso3ToName(partner)
    title = f"{countryName} ve {partnerName} Arası Dış Ticaret Raporu"
    author = 'Ülke Yönetim Sistemi'
    fileheader = FileHeader(title,author)
    mdReportString = fileheader + maintable
    while impexpFlag<2:
        impex = '1' if impexpFlag == 0 else '2'
        Products = impProducts if impexpFlag == 0 else expProducts
        totalImpExpValue =N_impTotal if impexpFlag==0 else N_expTotal
        productTable = productTableMd(country, partner, Products, impex,totalImpExpValue)
        impexpFlag = impexpFlag + 1
        mdReportString = mdReportString + productTable
    print(mdReportString)
    return mdReportString

def writeMdReport(filepath:str,reportString:str):
    with open (f"{filepath}",'w') as f:
        f.write(reportString)
    f.close()
    result=f"Report File saved as {filepath}"
    return filepath

def convertAndOpenDocx(filepath:str):
    docxFile=f"{docReportsDirectory}/{filepath.split('/')[-1].split('.')[0]+'.odt'}"
    print(f"hedef dosyaismi: {docxFile}")
    print(f"md dosyaismi: {filepath}")
    os.system(f"pandoc -f markdown -t odt {filepath} -o {docxFile}")

    #os.system(f"pandoc -f markdown-tex_math_dollars -t odt -o {docxFile} {filepath} --filter $HOME/.bin/pandoc-crossref --citeproc --reference-doc=referenceOdt.odt")
    #os.system(f"pandoc -f markdown-tex_math_dollars -t docx -o {docxFile} {filepath} --filter $HOME/.bin/pandoc-crossref --citeproc")
    os.system(f"libreoffice {docxFile}")
    return 0

def main(country='TUR', partner='AUS'): #impex , import 1; export 2
    if __name__=="__main__":
        country,partner=getArguments()
    countryName = lu.iso3ToName(country)
    partnerName = lu.iso3ToName(partner)
    filepath = f"{mdReportsDirectory}/{countryName}-{partnerName}_TradeReport.md".replace(' ','')

    impsoup = connectAndGetSoup(country,partner,'1')
    expsoup = connectAndGetSoup(country,partner,'2')
    reportString=mdReport(country,partner,impsoup,expsoup,5)
    print(reportString)
    writeMdReport(filepath,reportString)
    convertAndOpenDocx(filepath)
    return 0

    #return returnString


def getArguments(country:str = 'TUR'):
    try: 
       rv_country = sys.argv[1] #returned value:rv
    except:
        pass
    else:
       country=rv_country
    try: 
       rv_partner = sys.argv[2] #returned value:rv
    except:
        pass
    else:
       partner=rv_partner
    return country,partner
#def printDataOnShell(data):

if __name__=="__main__":
    main()
    
