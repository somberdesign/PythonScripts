
from SeriesManager_config import DB_PATH as config_dbpath
import sqlite3, easygui, contextlib, datetime, os
from tkinter import messagebox

class SeriesManager_Data(object):
	"""Interaction with datasource"""

	
	FILENAME_DB = config_dbpath
	LOGFILE = r"c:\logs\SeriesManager_Data.log"

	# from table Title_types
	TITLE_TYPE_SERIES = 1
	TITLE_TYPE_MOVIE = 2

	# from table Statuses
	STATUS_ACTIVE = 1
	STATUS_INACTIVE = 2

	SQL_GETINACTIVETITLES = """
		SELECT 
			t.title
			,COALESCE(use_count.total_views, 0) total_views
			,COALESCE(use_date.last_date_viewed, DATE('1970-01-01')) last_date_viewed
			,t.multiplier title_multiplier
			,t.id title_id
		FROM
			Titles t
			LEFT JOIN (SELECT title_id, COUNT(*) total_views FROM uses GROUP BY title_id) use_count ON t.id = use_count.title_id
			LEFT JOIN (SELECT title_id, MAX(datetime(date_used)) last_date_viewed FROM uses GROUP BY title_id) use_date ON t.id = use_date.title_id
		WHERE t.is_active = 0
	"""

	SQL_GET_LAST_MOVIE_TRANSITION_DATE = f"""
		SELECT MAX(st.transition_date)
		FROM
			status_transition st
			INNER JOIN Titles t on st.title_id = t.id
		WHERE t.title_type_id = {TITLE_TYPE_MOVIE} AND st.transition_to = {STATUS_INACTIVE};
	"""

	SQL_GET_LAST_MOVIE_USE_DATE = f"""
		SELECT MAX(u.date_used) AS most_recent_date
		FROM Uses u
		LEFT JOIN Titles t ON u.title_id = t.id
		WHERE t.title_type_id = {TITLE_TYPE_MOVIE};
	"""


	SQL_GETTITLES = """
		SELECT 
			t.title
			,COALESCE(use_count.total_views, 0) total_views
			,COALESCE(use_date.last_date_viewed, DATE('1970-01-01')) last_date_viewed
			,t.multiplier title_multiplier
			,t.id title_id
		FROM
			Titles t
			LEFT JOIN (SELECT title_id, COUNT(*) total_views FROM uses GROUP BY title_id) use_count ON t.id = use_count.title_id
			LEFT JOIN (SELECT title_id, MAX(datetime(date_used)) last_date_viewed FROM uses GROUP BY title_id) use_date ON t.id = use_date.title_id
		WHERE t.is_active = 1
	"""
	SQL_GET_TITLE_BY_TITLENAME = "SELECT id, title, is_active, multiplier, title_type_id FROM Titles WHERE LOWER(title) = '{0}'"
	SQL_INSERTTITLE = "insert into Titles (title, is_active, multiplier, title_type_id) VALUES(?, 1, ?, ?)"
	SQL_INSERTUSE = "INSERT INTO Uses (title_id, date_used) VALUES({0}, '{1}')"
	SQL_TITLEEXISTS = "SELECT CASE WHEN COUNT(*) = 1 THEN 1 ELSE 0 END titleExists FROM titles WHERE LOWER(title) = ?"
	SQL_TRANSITION_STATUS = "INSERT INTO status_transition (title_id, transition_to, transition_date) VALUES ({0}, {1}, '{2}')"
	SQL_UPDATETITLE_SETISACTIVE = "UPDATE Titles SET is_active = {1} WHERE LOWER(title) = '{0}'"

	def __enter__(self):
		self.Log_Message(f'Using database {SeriesManager_Data.FILENAME_DB}')

		self.conn = None
		try:
			self.conn = sqlite3.connect(SeriesManager_Data.FILENAME_DB)
		except Exception as ex:
			messagebox.showinfo(title=None, message=f'Error opening database file {SeriesManager_Data.FILENAME_DB}.\n{ex}')
		
		return self

	def __exit__(self, exception_type, exception_value, traceback):
		self.conn.commit()
		self.conn.close()

	def GetActiveTitles(self):
		allRecordRows = []

		for row in self.conn.execute(SeriesManager_Data.SQL_GETTITLES + " ORDER BY LOWER(t.title)"):
			newItem = [row[0], row[1], row[2], row[3], 1, 0, row[4]]
			allRecordRows.append(newItem)

		return allRecordRows

	def GetDisplayTitles(self, include_movies:bool):
		allRecordRows = []

		local_sql = " ORDER BY last_date_viewed DESC, total_views DESC"
		if not include_movies:
			local_sql = f" AND t.title_type_id <> {self.TITLE_TYPE_MOVIE} {local_sql}"
		full_sql = SeriesManager_Data.SQL_GETTITLES + local_sql
		for row in self.conn.execute(full_sql):
			newItem = [row[0], row[1], row[2], row[3], 1, 0, row[4]]
			allRecordRows.append(newItem)

		return allRecordRows

	def GetInactiveTitles(self):
		allRecordRows = []

		for row in self.conn.execute(SeriesManager_Data.SQL_GETINACTIVETITLES + " ORDER BY LOWER(t.title)"):
			newItem = [row[0], row[1], row[2], row[3], 1, 0, row[4]]
			allRecordRows.append(newItem)

		return allRecordRows

	def GetTitleByTitleName(self, titleName):
		sql = SeriesManager_Data.SQL_GET_TITLE_BY_TITLENAME.format(titleName.lower())
		with contextlib.closing(self.conn.cursor()) as cur:
			resultRow = cur.execute(sql).fetchone()

		return resultRow

	def get_last_movie_selection_date(self) -> datetime.datetime:
		sql = SeriesManager_Data.SQL_GET_LAST_MOVIE_USE_DATE
		with contextlib.closing(self.conn.cursor()) as cur:
			resultRow = cur.execute(sql).fetchone()

		return datetime.datetime.strptime(resultRow[0], "%Y-%m-%d %H:%M:%S") if resultRow and resultRow[0] else None

	def get_last_movie_transition_date(self) -> datetime.datetime:
		sql = SeriesManager_Data.SQL_GET_LAST_MOVIE_TRANSITION_DATE
		with contextlib.closing(self.conn.cursor()) as cur:
			resultRow = cur.execute(sql).fetchone()

		return datetime.datetime.strptime(resultRow[0], "%Y-%m-%d") if resultRow and resultRow[0] else None

	def InsertUse(self, titleId):
		sql = SeriesManager_Data.SQL_INSERTUSE.format(titleId, datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
		with contextlib.closing(self.conn.cursor()) as cur:
			cur.execute(sql)
		return


	def InsertTitle(self, title, multiplier, is_movie:bool):
		title_type_id = self.TITLE_TYPE_MOVIE if is_movie else self.TITLE_TYPE_SERIES
		with contextlib.closing(self.conn.cursor()) as cur:
			cur.execute(SeriesManager_Data.SQL_INSERTTITLE, [title, multiplier, title_type_id])
		return

	def SeriesExists(self, seriesTitle):
		with contextlib.closing(self.conn.cursor()) as cur:
			resultRow = cur.execute(SeriesManager_Data.SQL_TITLEEXISTS, [seriesTitle.lower()]).fetchone()

		return True if resultRow[0] == 1 else False

	def SetTitleIsActive(self, title, isActive):

		title = self.ScrubString(title)
		title_row = self.GetTitleByTitleName(title)
		title_id = title_row[0]
		title_status = self.STATUS_ACTIVE if isActive else self.STATUS_INACTIVE
		transition_sql = SeriesManager_Data.SQL_TRANSITION_STATUS.format(title_id, title_status, datetime.date.today().isoformat())

		with contextlib.closing(self.conn.cursor()) as cur:
			try:
				cur.execute(SeriesManager_Data.SQL_UPDATETITLE_SETISACTIVE.format(title.lower(), isActive))
				cur.execute(transition_sql)
			except Exception as ex:
				self.Log_Message(f'Exception in SetTitleIsActive({title}, {isActive}): {ex}')
		return
		
	def ScrubString(self, instring):
		return instring.replace("'", "''")

	def TransitionToActive(self, title_id):
		with contextlib.closing(self.conn.cursor()) as cur:
			try:
				cur.execute(SeriesManager_Data.SQL_TRANSITION_STATUS.format(title_id, self.STATUS_ACTIVE, datetime.date.today().isoformat()))
			except Exception as ex:
				self.Log_Message(f'Exception in TransitionToActive({title_id}): {ex}')
		return

	def TransitionToInactive(self, title_id):
		with contextlib.closing(self.conn.cursor()) as cur:
			try:
				cur.execute(SeriesManager_Data.SQL_TRANSITION_STATUS.format(title_id, self.STATUS_INACTIVE, datetime.date.today().isoformat()))
			except Exception as ex:
				self.Log_Message(f'Exception in TransitionToInactive({title_id}): {ex}')
		return

	def Log_Message(self, message:str):
		with open(self.LOGFILE, 'a') as file:
			file.write(f'{datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")} - {message}\n')
		print(message)

		

