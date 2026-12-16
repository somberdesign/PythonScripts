
import random, math, FreeSimpleGUI as sg, SeriesManager_Data as data, contextlib
from tkinter import *
from datetime import datetime, date, timedelta
import os
from SeriesManager_config import LOGFILE

FONT_LABEL = ("Helvetica", 10, "bold")
KEY_LISTBOX_ACTIVETITLES = "__ACTIVETITLES__"
KEY_LISTBOX_INACTIVETITLES = "__INACTIVETITLES__"
KEY_DISPLAYTEXT = "__DISPLAYTEXT__"
KEY_ADD_TITLE = "__ADDITEM_TITLE__"
KEY_ADD_IS_MOVIE = "__ADDITEM_IS_MOVIE__"
KEY_ADD_MULTIPLIER = "__ADDITEM_MULTIPLIER__"
LASTVIEWEDDATE_DISPLAY_COLUMN_WIDTH = 10
MAX_MULTIPLIER_SLIDER_VALUE = 500
MIN_DAYS_BETWEEN_MOVIE_SELECTION = 5 # don't consider movies unless the last one was viewed at least this many days ago

# from table Title_types
TITLE_TYPE_SERIES = 1
TITLE_TYPE_MOVIE = 2

idx_title = 0
idx_totalViews = 1
idx_lastDateViewed = 2
idx_titleMultiplier = 3
idx_finalMultiplier = 4
idx_highTicketNumber = 5
idx_titleId = 6

activeRecordCount = None

DisplayColumns = [idx_highTicketNumber, idx_titleMultiplier, idx_totalViews, idx_title, idx_lastDateViewed]

def GetDisplayText(oData):
	global activeRecordCount

	def GetOutput(allRecordRows, maxColumnWidth):
		displayText = ""
		for row in allRecordRows:
			for i in DisplayColumns:
				if i == idx_lastDateViewed:

					date_obj = None
					try:
						date_obj = datetime.strptime(row[i], "%Y-%m-%d %H:%M:%S")
					except ValueError:
						date_obj = None

					date_text = '---' if date_obj is None else date_obj.strftime("%m/%d")
					displayText += "{0}".format(date_text.ljust(maxColumnWidth[i] + 2))
				elif i == idx_highTicketNumber:
					pass # don't display this column
					# displayText += "{0}".format(str(math.floor(float(row[i]))).ljust(8))
				else:
					displayText += "{0}".format(str(row[i]).ljust(maxColumnWidth[i] + 2))
			displayText += "\n"
		
		return displayText

	allRecordRows = oData.GetDisplayTitles(global_include_movies['is_display_movies'])
	activeRecordCount = len(allRecordRows)

	max_column_width = [0, 0, 0, 0, 0, 0, 0]
	PerformCalculations(allRecordRows, max_column_width)

	return GetOutput(allRecordRows, max_column_width)


def get_add_item_window():
	txtDisplay = sg.Text("", key=KEY_DISPLAYTEXT, font=("Courier New", 10), size=(50,1), text_color="red")
	sldMultiplier = sg.Slider(range=(1, MAX_MULTIPLIER_SLIDER_VALUE), default_value=10, orientation="horizontal", size=(50, 20), key=KEY_ADD_MULTIPLIER)
	lblMultiplier = sg.Text("\nMultiplier", font=FONT_LABEL, size=(12,2))
	inputText = sg.InputText(key=KEY_ADD_TITLE)
	cbMovie = sg.Checkbox("Movie", default=False, key=KEY_ADD_IS_MOVIE)

	lblTitle = sg.Text	 ("Series Name", font=FONT_LABEL, size=(12,1))
	
	
	layout = [
		[txtDisplay],
		[lblTitle, inputText, cbMovie],
		[lblMultiplier, sldMultiplier],
		[],
		[sg.Button('Ok'), sg.Button('Cancel')]
	]
	
	window = sg.Window("Add Item", layout, finalize=True)
	inputText.SetFocus()

	return window


# this is the main window: "Series Picker"
def GetDisplayWindow():

	btnLotteryDraw = sg.Button("Lottery Draw")
	btnManageSeries = sg.Button("Manage Series")
	btnAddSeries = sg.Button("Add Item")
	btnExit = sg.Button("Exit")
	text_content = GetDisplayText(oData)
	txtDisplay = sg.Text(text_content, key=KEY_DISPLAYTEXT, font=("Courier New", 10))

	header_display_content : str | None = None
	if global_include_movies['is_display_movies']:
		header_display_content = f'Displaying {text_content.count(chr(10))} items'
	else:
		header_display_content = f'Displaying {text_content.count(chr(10))} items\nexcluding movies until {global_include_movies["next_date_todisplay"]:%Y-%m-%d}'
	header_display = sg.Text(header_display_content)


	layout = [
				[btnLotteryDraw, btnAddSeries, btnManageSeries, btnExit, header_display],
				[sg.Column([[txtDisplay]], scrollable=True, vertical_scroll_only=True, expand_x=True, expand_y=True)],
			 ]

	return sg.Window("Series Picker", layout, size=(600, 900))

def GetManageSeriesWindow(oData):
	
	activeItems = oData.GetActiveTitles()
	inactiveItems = oData.GetInactiveTitles()
	
	activeTitles = []
	for row in activeItems:
		activeTitles.append(row[idx_title])

	inactiveTitles = []
	for row in inactiveItems:
		inactiveTitles.append(row[idx_title])

	cboActiveTitles = sg.Listbox(values=activeTitles, size=(30, 8), key=KEY_LISTBOX_ACTIVETITLES, enable_events=True)
	txtMarkInactive = sg.Text("Active Items", font=FONT_LABEL, justification="center")
	cboInactiveTitles = sg.Listbox(values=inactiveTitles, size=(30, 8), key=KEY_LISTBOX_INACTIVETITLES, enable_events=True)
	txtMarkActive = sg.Text("Inactive Items", font=FONT_LABEL, justification="center")
	btnDone = sg.Button("Done")

	activeLayout = [
		[txtMarkInactive],
		[cboActiveTitles]
		]

	inactiveLayout = [
		[txtMarkActive],
		[cboInactiveTitles]
		]
	layout = [
			[sg.Column(activeLayout), sg.Column(inactiveLayout)],
			[btnDone]
		]

	return sg.Window("Manage Series", layout)

def perform_add_series(oData):
	addWindow = get_add_item_window()
	doneWithSeries = False

	while not doneWithSeries:
		addEvent, addValues = addWindow.Read()

		if addEvent == "Ok":
			title = addValues[KEY_ADD_TITLE]
			multiplier = addValues[KEY_ADD_MULTIPLIER] / 10
			is_movie = addValues[KEY_ADD_IS_MOVIE]
			seriesExists = oData.SeriesExists(title)
			if seriesExists == True:
				addWindow[KEY_DISPLAYTEXT]("That series already exists")
			else:
				oData.InsertTitle(title, multiplier, is_movie)
				addWindow.close()
				return

		if addEvent is None or addEvent == "Cancel":
			addWindow.close()
			return


def PerformCalculations(allRecordRows, maxColumnWidth):
	baseMultiplier = 0.1
	baseMultiplierValue = 1
	highTicketTotal = 0
	for row in allRecordRows:
		
		# calculate multiplier
		row[idx_finalMultiplier] = round(baseMultiplierValue * row[idx_titleMultiplier], 2)
		highTicketTotal += row[idx_finalMultiplier] * 100
		row[idx_highTicketNumber] = highTicketTotal
		baseMultiplierValue += baseMultiplierValue * baseMultiplier

		# find max column widths
		for i in range(0, len(allRecordRows[0])):
			if i == idx_lastDateViewed:
				maxColumnWidth[i] = LASTVIEWEDDATE_DISPLAY_COLUMN_WIDTH
			else:
				maxColumnWidth[i] = len(str(row[i])) if len(str(row[i])) > maxColumnWidth[i] else maxColumnWidth[i]



def PerformDraw(oData):
	allRecordRows = oData.GetDisplayTitles(global_include_movies['is_display_movies']) # this must be the same function that appears in GetDisplayText
	maxColumnWidth = [0, 0, 0, 0, 0, 0, 0]
	PerformCalculations(allRecordRows, maxColumnWidth)

	highestTicketNumber = 0
	for row in allRecordRows:
		highestTicketNumber = row[idx_highTicketNumber] if row[idx_highTicketNumber] > highestTicketNumber else highestTicketNumber
	highestTicketNumber = math.floor(highestTicketNumber + highestTicketNumber * 0.1)

	goldenTicket = random.randrange(highestTicketNumber)
	Log_Message(f'highestTicketNumber={highestTicketNumber}, goldenTicket={goldenTicket}')

	selectedIdx = 0
	outText = ""
	for i in range(0, len(allRecordRows)):
		if goldenTicket <= allRecordRows[i][idx_highTicketNumber]:
			selectedIdx = i
			break

	oData.InsertUse(allRecordRows[selectedIdx][idx_titleId])


def PerformManageSeries(oData):

	while True:
		manageWindow = GetManageSeriesWindow(oData)
		manageEvent, manageValues = manageWindow.Read()

		if manageEvent is None or manageEvent == "Done": # go back to main display window
			manageWindow.close()
			return

		if len(manageValues[KEY_LISTBOX_ACTIVETITLES]) > 0:
			oData.SetTitleIsActive(manageValues[KEY_LISTBOX_ACTIVETITLES][0], 0)
			manageWindow.close()

		if len(manageValues[KEY_LISTBOX_INACTIVETITLES]) > 0:
			oData.SetTitleIsActive(manageValues[KEY_LISTBOX_INACTIVETITLES][0], 1)
			manageWindow.close()

def Log_Message(message:str):
	with open(LOGFILE, 'a') as file:
		file.write(f'{datetime.now().strftime("%Y-%m-%d %H:%M:%S")} - {message}\n')
	print(message)

###########################################################################################

Log_Message('Executing Series Manager')

with data.SeriesManager_Data() as oData:

	# only include movies if enough time has passed since the last movie selection
	last_transition = oData.get_last_movie_transition_date()
	last_transition_date = last_transition.date() if last_transition is not None else date.today() - timedelta(days=100)
	delta = date.today() - last_transition_date
	global_include_movies =  {
		'next_date_todisplay': last_transition_date + timedelta(days=MIN_DAYS_BETWEEN_MOVIE_SELECTION),
		'is_display_movies': delta.days >= MIN_DAYS_BETWEEN_MOVIE_SELECTION
	}


	displayWindow = GetDisplayWindow()

	try:
		while True:

			event, values = displayWindow.Read()
			
			if isinstance(activeRecordCount, int):
				displayWindow.TKroot.title = (f'Series Manager ({activeRecordCount} active titles)')

			if event is None or event == "Exit":
				break

			if event == "Add Item":
				displayWindow.close()
				perform_add_series(oData)
				displayWindow = GetDisplayWindow()

			if event == "Lottery Draw":
				PerformDraw(oData)
				displayWindow[KEY_DISPLAYTEXT](GetDisplayText(oData))

			if event == "Manage Series":
				displayWindow.close()
				PerformManageSeries(oData)
				displayWindow = GetDisplayWindow()
	except Exception as ex:
		Log_Message(f'Exception in main loop: {ex}')

Log_Message('Terminated Series Manager')



