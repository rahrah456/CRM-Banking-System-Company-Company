import models as m
import views as v
import pandas as pd

#from controllers import loginController

class loginController():
	def __init__(self, username, password):
		self.test_username = username
		self.test_password = password
		test_customer = m.customer(self.test_username, self.test_password)

	def validate_user_input(self):
		# check if lengths are between 5 and 20 characters
		if len(self.test_username) < 5 or len(self.test_username) > 20:
			return 1
		if len(self.test_password) < 5 or len(self.test_password) > 20:
			return 2

		# call the model to check if the username and password match

		if test_customer.checkusername():
			if test_customer.checkpassword():
				return 0
			else:
				return 3 # Username does not match databse
		else:
			return 4 # Username and passwor does not match databse
		return 0


	