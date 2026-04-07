#!venv/bin/python3
import requests
import sys
import datetime as dt
import cnlook as lu
from bs4 import BeautifulSoup 
from py_markdown_table.markdown_table import markdown_table as md_table

# Country standart codes: iso3166-1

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

def extractDataFromSoup(soup):
    data = []
    itemd = {} 
    table = soup.find('table', id="ctl00_PageContent_MyGridView1")
#    figures=table.find_all('td', title='Direct Data')
    figures=table.find_all(lambda tag: tag.name =='td' and tag.get('title') == 'Direct Data' or tag.get('title') == 'Mirror data')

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
        itemd[th2] = labels[i]
        itemd[th_data] = int(finalValues[i].text.replace(',',''))*1000
        data.append(itemd.copy())

    return data





# generating first two items of dictionaries for every element of data list:
#    for i,val in enumerate(codesAndLabels):
#        if (i%2) == 0:
#            itemd[th1] = val.text.replace('\n','')
#            itemd[th2] = codesAndLabels[i+1].text.replace('\xa0','')
#            data.append(itemd.copy()) #if you don't use copy every element becomes the last one

#    for i,pre in enumerate(data):
#        pre[th_data] = int(finalValues[i].textreplace(',','')) *1000

#For every element of data, adding new tree data components of the dictionary
#    c =  0
#    for i,pre in enumerate(data):
#        try:
#            pre[th3] = int(figures[c].text.replace(',','')) *1000
#        except:
#            pre[th3] = '-'
#        try:
#            pre[th4] = int(figures[c+1].text.replace(',','')) *1000
#        except:
#            pre[th4] = '-'
#        try:
#            pre[th5] = int(figures[c+2].text.replace(',','')) *1000
#        except:
#            pre[th5] = '-'
#        c = c+3
#    return data


#def clearDataForLastYear(data):
#    keylist = list(data[0])
#    lastkey = keylist[-1]
#    lastyear = lastkey.split()[-1]
#    lastvalue = data[0][lastkey]
#    for dic in data:
#        year=data[0].
#    year = lastkey.split()[-1]

def human_format(num):
    magnitude = 0
    while abs(num) >= 1000:
        magnitude += 1
        num /= 1000.0
    # add more suffixes if you need them
    return '%.3f%s' % (num, ['', 'K', 'M', 'B', 'T', 'P'][magnitude])
def extractAndSeperateDataForNproducts(soup,n):
    data=extractDataFromSoup(soup)
    main = data[0]
    products = [product for product in data[1:n+1]]
    return main,products
def allReportData(impsoup,expsoup,n):
    impTotal,impProducts=extractAndSeperateDataForNproducts(impsoup,n)
    expTotal,expProducts=extractAndSeperateDataForNproducts(expsoup,n)
    return impTotal,expTotal,impProducts,expProducts
def shellReport(country,partner,impsoup,expsoup,n):
    impTotal,expTotal,impProducts,expProducts=allReportData(impsoup,expsoup,n)
    lastkey=list(impTotal.keys())[-1]
    year=lastkey.split()[-1]
    impValue=impTotal[f"{lastkey}"]
    expValue=expTotal[f"{lastkey}"]
    tradeVolume=impValue+expValue
    countryName = lu.iso3ToName(country)
    partnerName = lu.iso3ToName(partner)
    print(f"\n Trade Values Between {countryName} and {partnerName} in {year}\n" +  "*******************************************************")
    print(f"Import of {countryName} from {partnerName} ($): {impValue}")
    print(f"Export of {countryName} to {partnerName} ($): {expValue}")
    print(f"Total Trade Volume between {countryName} and {partnerName} ($): {tradeVolume}\n")


def main(country='TUR', partner='AUS'): #impex , import 1; export 2
    if __name__=="__main__":
        country,partner=getArguments()
    impex = '1'
    soup = connectAndGetSoup(country,partner,impex)
    dataImp = extractDataFromSoup(soup)
    impex = '2'
    soup = connectAndGetSoup(country,partner,impex)
    dataExp = extractDataFromSoup(soup)
    lastimp = 1
    lastexp = 1
    if dataImp == 'No Data':
        print("no import data")
        lastimp = '-'
        importValueString = lastimp
        lastkey = 'na'
    else:
        for key,val in dataImp[0].items():
            #print(f"{country} - {partner} ithalat verisi")
            #print(key,":",val)
            laskey = key
            lastimp = val
    if dataExp == 'No Data':
        print("no import data")
        lastexp = '-'
        ExportValueString = lastexp
        lastkey = 'na'
    else:
        for key,val in dataExp[0].items():
            #print(f"{country} - {partner} ihracat verisi")
            #print(key,":",val)
            lastexp =val
            lastkey = key
    
    importValueString = human_format(int(lastimp))
    exportValueString = human_format(int(lastexp)) 
    tradeVolumeString = human_format(int(lastimp+lastexp))


    year = lastkey.split()[-1]
    countryName = lu.iso3ToName(country)
    partnerName = lu.iso3ToName(partner)
    print(f"\n Trade Values Between {countryName} and {partnerName} in {year}\n" +  "*******************************************************")
    print(f"Import of {countryName} from {partnerName} ($): {importValueString}")
    print(f"Export of {countryName} to {partnerName} ($): {exportValueString}")
    print(f"Total Trade Volume between {countryName} and {partnerName} ($): {tradeVolumeString}\n")
    return dataImp,dataExp,importValueString,exportValueString,tradeVolumeString,year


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
    
