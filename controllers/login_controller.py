import models as m
import views as v
import pandas as pd

#from controllers import loginController

class loginController():
	def __init__(self, username, password):
		self.test_username = username
		self.test_password = password

	def validate_user_input(self):
		# check if lengths are between 5 and 20 characters
		if len(self.test_username) < 5 or len(self.test_username) > 20:
			return False
		if len(self.test_password) < 5 or len(self.test_password) > 20:
			return False

		# call the model to check if the username and password match
		return True



	