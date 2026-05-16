import json
from flask import Flask, render_template, abort
from requests import Session
from requests.exceptions import ConnectionError, Timeout, TooManyRedirects

from distutils.util import strtobool
from datetime import datetime

app = Flask(__name__)

class Coin:
	def __init__(self, ticker, name, rank, price, percentChange24h):
		self.ticker = ticker
		self.name = name
		self.rank = rank
		self.price = price
		self.percent_change_24h = percentChange24h

class CroWallet:
	def __init__(self, address, balanceBaseCro, bondedBalanceBaseCro, rewardsBaseCro, totalBalanceBaseCro):
		self.address = address
		self.balanceBaseCro = balanceBaseCro
		self.bondedBalanceBaseCro = balanceBaseCro
		self.rewardsBaseCro = rewardsBaseCro
		self.totalBalanceBaseCro = totalBalanceBaseCro
	
	@property
	def balance(self):
		return self.balanceBaseCro / 100000000
	
	@property
	def bondedBalance(self):
		return self.bondedBalanceBaseCro / 100000000
	
	@property
	def rewards(self):
		return self.rewardsBaseCro / 100000000

	@property
	def totalBalance(self):
		return self.totalBalanceBaseCro / 100000000





def getCmcData(apiKey, url, endpoint, tickers):
	# prepare the request
	requestUrl = url + endpoint
	parameters = {
		'symbol' : tickers,
		'convert' : 'EUR',
		'aux' : 'cmc_rank'
	}
	headers = {
		'Accepts': 'application/json',
		'X-CMC_PRO_API_KEY': apiKey
	}
	
	#send the request
	session = Session()
	session.headers.update(headers)
	response = session.get(requestUrl, params=parameters).json()
	
	return response


# def prepCmcData(rawData, tickers):
# 	data = rawData
# 	for coin in tickers.split(","):
# 		#on the sandbox version, CMC sometimes replaces the value for price change with "None", which throw an error when converting to float -> we juste replace it by 0
# 		if data["data"][coin]["quote"]["EUR"]["percent_change_24h"] == None:
# 			data["data"][coin]["quote"]["EUR"]["percent_change_24h"] = 0
		
# 		data["data"][coin]["quote"]["EUR"]["price"] = round(float(data["data"][coin]["quote"]["EUR"]["price"]), 4)
# 		data["data"][coin]["quote"]["EUR"]["percent_change_24h"] = round(float(data["data"][coin]["quote"]["EUR"]["percent_change_24h"]), 2)
	
# 	return data

def prepCmcData(data):
	coins = []
	for i in data["data"].items():
		coin = Coin(i[0], i[1]["name"], i[1]["cmc_rank"], i[1]["quote"]["EUR"]["price"], i[1]["quote"]["EUR"]["percent_change_24h"])
		coins.append(coin)
	
	updatedOn = datetime.strptime(data["status"]["timestamp"], "%Y-%m-%dT%H:%M:%S.%fZ")
	return coins, updatedOn


def getCroData(url, endpoint, wallet):
	#prepare the request
	requestUrl = url + endpoint + "/" + wallet
	
	#send the request
	session = Session()
	response = session.get(requestUrl).json()
	
	return response

def prepCroData(rawData, croPrice):
	data = rawData
	for i in ["balance", "bondedBalance", "totalRewards", "totalBalance"]:
		data["result"][i][0]["amount"] = round(float(data["result"][i][0]["amount"]) / 100000000, 6)
		data["result"][i][0]["eurValue"] = round(float(data["result"][i][0]["amount"]) * float(croPrice), 3)
	
	return data




@app.route('/')
@app.route('/dashboard/')
def display_dashboard():
	with open("./config.json", "r") as configFile :
		conf = json.loads(configFile.read())
		if strtobool(conf["testMode"]):
			conf.update(conf["test"])
		else:
			conf.update(conf["run"])
		conf.pop("test")
		conf.pop("run")
		#print(json.dumps(conf, indent = 3))
	
	
	try :
		cmcData = getCmcData(url = conf["coinMarketCap"]["apiUrl"], endpoint = conf["coinMarketCap"]["endpoint"], tickers = conf["coinMarketCap"]["tickers"], apiKey = conf["coinMarketCap"]["apiKey"])
		#print(cmcData)
	except(ConnectionError, Timeout, TooManyRedirects) as e:
		print(e)
		
	cmcData,updatedOn = prepCmcData(cmcData)
	
	
	try:
		croData = getCroData(url = conf["cryptoOrgChain"]["apiUrl"], endpoint = conf["cryptoOrgChain"]["endpoint"], wallet = conf["cryptoOrgChain"]["accountAddress"])
		print(croData)
	except(ConnectionError, Timeout, TooManyRedirects) as e:
		print(e)
		
	croData = prepCroData(croData, 1)
	
	
	darkmode = bool(strtobool(conf["darkMode"]))
	
	return render_template('dashboard.html', date = updatedOn, cmc = cmcData, cro = croData, darkmode = darkmode, test = bool(strtobool(conf["testMode"])))







if __name__ == '__main__':
	app.run(debug = True)