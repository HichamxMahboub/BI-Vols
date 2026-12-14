USE FlightsDW;
GO
IF SCHEMA_ID('bronze') IS NULL EXEC('CREATE SCHEMA bronze');
IF SCHEMA_ID('silver') IS NULL EXEC('CREATE SCHEMA silver');
IF SCHEMA_ID('gold') IS NULL EXEC('CREATE SCHEMA gold');
GO
CREATE TABLE bronze.Flights (ligne_source bigint PRIMARY KEY,
  [FL_DATE] nvarchar(255) NULL,
  [AIRLINE] nvarchar(255) NULL,
  [AIRLINE_DOT] nvarchar(255) NULL,
  [AIRLINE_CODE] nvarchar(255) NULL,
  [DOT_CODE] nvarchar(255) NULL,
  [FL_NUMBER] nvarchar(255) NULL,
  [ORIGIN] nvarchar(255) NULL,
  [ORIGIN_CITY] nvarchar(255) NULL,
  [DEST] nvarchar(255) NULL,
  [DEST_CITY] nvarchar(255) NULL,
  [CRS_DEP_TIME] nvarchar(255) NULL,
  [DEP_TIME] nvarchar(255) NULL,
  [DEP_DELAY] nvarchar(255) NULL,
  [TAXI_OUT] nvarchar(255) NULL,
  [WHEELS_OFF] nvarchar(255) NULL,
  [WHEELS_ON] nvarchar(255) NULL,
  [TAXI_IN] nvarchar(255) NULL,
  [CRS_ARR_TIME] nvarchar(255) NULL,
  [ARR_TIME] nvarchar(255) NULL,
  [ARR_DELAY] nvarchar(255) NULL,
  [CANCELLED] nvarchar(255) NULL,
  [CANCELLATION_CODE] nvarchar(255) NULL,
  [DIVERTED] nvarchar(255) NULL,
  [CRS_ELAPSED_TIME] nvarchar(255) NULL,
  [ELAPSED_TIME] nvarchar(255) NULL,
  [AIR_TIME] nvarchar(255) NULL,
  [DISTANCE] nvarchar(255) NULL,
  [DELAY_DUE_CARRIER] nvarchar(255) NULL,
  [DELAY_DUE_WEATHER] nvarchar(255) NULL,
  [DELAY_DUE_NAS] nvarchar(255) NULL,
  [DELAY_DUE_SECURITY] nvarchar(255) NULL,
  [DELAY_DUE_LATE_AIRCRAFT] nvarchar(255) NULL);
CREATE TABLE silver.Candidats (ligne_source bigint PRIMARY KEY,
  [FL_DATE] date NULL,
  [AIRLINE] nvarchar(255) NULL,
  [AIRLINE_DOT] nvarchar(255) NULL,
  [AIRLINE_CODE] nvarchar(255) NULL,
  [DOT_CODE] decimal(18,2) NULL,
  [FL_NUMBER] decimal(18,2) NULL,
  [ORIGIN] nvarchar(255) NULL,
  [ORIGIN_CITY] nvarchar(255) NULL,
  [DEST] nvarchar(255) NULL,
  [DEST_CITY] nvarchar(255) NULL,
  [CRS_DEP_TIME] decimal(18,2) NULL,
  [DEP_TIME] decimal(18,2) NULL,
  [DEP_DELAY] decimal(18,2) NULL,
  [TAXI_OUT] decimal(18,2) NULL,
  [WHEELS_OFF] decimal(18,2) NULL,
  [WHEELS_ON] decimal(18,2) NULL,
  [TAXI_IN] decimal(18,2) NULL,
  [CRS_ARR_TIME] decimal(18,2) NULL,
  [ARR_TIME] decimal(18,2) NULL,
  [ARR_DELAY] decimal(18,2) NULL,
  [CANCELLED] decimal(18,2) NULL,
  [CANCELLATION_CODE] nvarchar(255) NULL,
  [DIVERTED] decimal(18,2) NULL,
  [CRS_ELAPSED_TIME] decimal(18,2) NULL,
  [ELAPSED_TIME] decimal(18,2) NULL,
  [AIR_TIME] decimal(18,2) NULL,
  [DISTANCE] decimal(18,2) NULL,
  [DELAY_DUE_CARRIER] decimal(18,2) NULL,
  [DELAY_DUE_WEATHER] decimal(18,2) NULL,
  [DELAY_DUE_NAS] decimal(18,2) NULL,
  [DELAY_DUE_SECURITY] decimal(18,2) NULL,
  [DELAY_DUE_LATE_AIRCRAFT] decimal(18,2) NULL,
  erreur varchar(50) NULL);
CREATE TABLE silver.Rejets (ligne_source bigint PRIMARY KEY, motif varchar(50) NOT NULL, donnees_brutes nvarchar(max) NOT NULL);
CREATE TABLE silver.Flights (ligne_source bigint NOT NULL,
  [FL_DATE] date NULL,
  [AIRLINE] nvarchar(255) NULL,
  [AIRLINE_DOT] nvarchar(255) NULL,
  [AIRLINE_CODE] varchar(10) NULL,
  [DOT_CODE] decimal(18,2) NULL,
  [FL_NUMBER] decimal(18,2) NULL,
  [ORIGIN] varchar(10) NULL,
  [ORIGIN_CITY] nvarchar(255) NULL,
  [DEST] varchar(10) NULL,
  [DEST_CITY] nvarchar(255) NULL,
  [CRS_DEP_TIME] decimal(18,2) NULL,
  [DEP_TIME] decimal(18,2) NULL,
  [DEP_DELAY] decimal(18,2) NULL,
  [TAXI_OUT] decimal(18,2) NULL,
  [WHEELS_OFF] decimal(18,2) NULL,
  [WHEELS_ON] decimal(18,2) NULL,
  [TAXI_IN] decimal(18,2) NULL,
  [CRS_ARR_TIME] decimal(18,2) NULL,
  [ARR_TIME] decimal(18,2) NULL,
  [ARR_DELAY] decimal(18,2) NULL,
  [CANCELLED] decimal(18,2) NULL,
  [CANCELLATION_CODE] nvarchar(255) NULL,
  [DIVERTED] decimal(18,2) NULL,
  [CRS_ELAPSED_TIME] decimal(18,2) NULL,
  [ELAPSED_TIME] decimal(18,2) NULL,
  [AIR_TIME] decimal(18,2) NULL,
  [DISTANCE] decimal(18,2) NULL,
  [DELAY_DUE_CARRIER] decimal(18,2) NULL,
  [DELAY_DUE_WEATHER] decimal(18,2) NULL,
  [DELAY_DUE_NAS] decimal(18,2) NULL,
  [DELAY_DUE_SECURITY] decimal(18,2) NULL,
  [DELAY_DUE_LATE_AIRCRAFT] decimal(18,2) NULL);
CREATE UNIQUE INDEX UX_Silver_Vol ON silver.Flights ([FL_DATE], [DOT_CODE], [AIRLINE_CODE], [FL_NUMBER], [ORIGIN], [DEST], [CRS_DEP_TIME]);
CREATE TABLE gold.Dim_Date(date_key int PRIMARY KEY,full_date date UNIQUE NOT NULL,year smallint,quarter tinyint,month tinyint,day tinyint,day_of_week tinyint,is_weekend bit);
CREATE TABLE gold.Dim_Airline(airline_key int IDENTITY PRIMARY KEY,dot_code int NOT NULL,airline_code varchar(10) NOT NULL,airline_name nvarchar(255),airline_dot nvarchar(255), UNIQUE(dot_code,airline_code));
CREATE TABLE gold.Dim_Airport(airport_key int IDENTITY PRIMARY KEY,airport_code varchar(10) UNIQUE NOT NULL,airport_city nvarchar(255),city_name nvarchar(255),state varchar(10));
CREATE TABLE gold.Dim_Time(time_key int PRIMARY KEY,hour int,minute int,time_label varchar(5));
CREATE TABLE gold.Dim_Cancellation(cancellation_key varchar(1) PRIMARY KEY,reason nvarchar(100));
CREATE TABLE gold.Fact_Flights(flight_id bigint IDENTITY PRIMARY KEY,date_key int NOT NULL REFERENCES gold.Dim_Date(date_key),airline_key int NOT NULL REFERENCES gold.Dim_Airline(airline_key),origin_airport_key int NOT NULL REFERENCES gold.Dim_Airport(airport_key),dest_airport_key int NOT NULL REFERENCES gold.Dim_Airport(airport_key),CRS_DEP_TIME int NOT NULL REFERENCES gold.Dim_Time(time_key),CRS_ARR_TIME int NOT NULL REFERENCES gold.Dim_Time(time_key),CANCELLATION_CODE varchar(1) NOT NULL REFERENCES gold.Dim_Cancellation(cancellation_key),FL_NUMBER int NOT NULL,[DEP_TIME] decimal(18,2) NULL,[DEP_DELAY] decimal(18,2) NULL,[TAXI_OUT] decimal(18,2) NULL,[WHEELS_OFF] decimal(18,2) NULL,[WHEELS_ON] decimal(18,2) NULL,[TAXI_IN] decimal(18,2) NULL,[ARR_TIME] decimal(18,2) NULL,[ARR_DELAY] decimal(18,2) NULL,[CANCELLED] decimal(18,2) NULL,[DIVERTED] decimal(18,2) NULL,[CRS_ELAPSED_TIME] decimal(18,2) NULL,[ELAPSED_TIME] decimal(18,2) NULL,[AIR_TIME] decimal(18,2) NULL,[DISTANCE] decimal(18,2) NULL,[DELAY_DUE_CARRIER] decimal(18,2) NULL,[DELAY_DUE_WEATHER] decimal(18,2) NULL,[DELAY_DUE_NAS] decimal(18,2) NULL,[DELAY_DUE_SECURITY] decimal(18,2) NULL,[DELAY_DUE_LATE_AIRCRAFT] decimal(18,2) NULL);
CREATE UNIQUE INDEX UX_Gold_Vol ON gold.Fact_Flights(date_key,airline_key,FL_NUMBER,origin_airport_key,dest_airport_key,CRS_DEP_TIME);
CREATE TABLE bronze.Dim_Date (
  [FL_DATE] nvarchar(255) NULL);
CREATE TABLE silver.Dim_Date (date_key int PRIMARY KEY, full_date date NOT NULL, year smallint, quarter tinyint, month tinyint, day tinyint, day_of_week tinyint, is_weekend bit);
CREATE TABLE bronze.Dim_Airline (
  [DOT_CODE] nvarchar(255) NULL,
  [AIRLINE_CODE] nvarchar(255) NULL,
  [AIRLINE] nvarchar(255) NULL,
  [AIRLINE_DOT] nvarchar(255) NULL);
CREATE TABLE silver.Dim_Airline (dot_code int NOT NULL, airline_code varchar(10) NOT NULL, airline_name nvarchar(255), airline_dot nvarchar(255), PRIMARY KEY(dot_code,airline_code));
CREATE TABLE bronze.Dim_Airport (
  [airport_code] nvarchar(255) NULL,
  [airport_city] nvarchar(255) NULL);
CREATE TABLE silver.Dim_Airport (airport_code varchar(10) PRIMARY KEY, airport_city nvarchar(255), city_name nvarchar(255), state varchar(10));
CREATE TABLE bronze.Dim_Time (
  [hhmm] nvarchar(255) NULL);
CREATE TABLE silver.Dim_Time (time_key int PRIMARY KEY, hour int, minute int, time_label varchar(5));
CREATE TABLE bronze.Dim_Cancellation (
  [code] nvarchar(255) NULL);
CREATE TABLE silver.Dim_Cancellation (cancellation_key varchar(1) PRIMARY KEY, reason nvarchar(100));
