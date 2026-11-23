\# Agricultural Database



\## Overview



This application serves as an agricultural application that allows users to query for agricultural data. We utilize PostgreSQL and agricultural data from the FAOSTAT Crops dataset. We use natural language processing and questions to retrieve and compare agriculture data.



`agriculture\_db`



\## Database Structure



Our database contains nine tables:



\- `country`

\- `country\_region`

\- `crop`

\- `element`

\- `item`

\- `livestock`

\- `observation`

\- `region`

\- `satellite\_result`



We created an `faostat\_s` table which stores faostat data



Two views have been created to access different parts of the data



\- `agricultural\_data`: We standardized agricultural data to display units 

\- `country\_agricultural`: Displays and limits view to the 6 countries we originally defined in our project outline



\### Setup Instructions



We can either restore the database dump that has been provided or run these SQL commands provided below.





\### Database Dump Restore

createdb -U postgres agriculture\_db



pg\_restore -U postgres -d agriculture\_db agriculture\_db.dump



\### Setup



First, create the agriculture\_db database and set up original tables.



1\. Create the table



psql -U postgres -d agriculture\_db -f database/setup.sql



2\. Import FAOSTAT data



Download the dataset from: https://www.fao.org/faostat/en/#data/QCL



Connect to PostgreSQL and import the CSV: \\copy faostat\_s FROM 'C:/FAOSTAT/data/Production\_Crops\_Livestock\_E\_All\_Data\_(Normalized).csv' CSV HEADER



3\. Create the view



psql -U postgres -d agriculture\_db -f database/faostat\_views.sql



4\. Run queries



psql -U postgres -d agriculture\_db -f database/country\_agricultural.sql



\## Database Access



We created a role named agricultural\_agent for our LLM agent, and granted access with read-only permissions.



A database dump can be created by:



pg\_dump -U postgres -d agriculture\_db -Fc -f agriculture\_db.dump



