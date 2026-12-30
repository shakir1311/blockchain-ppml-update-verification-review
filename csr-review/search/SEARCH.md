# Search

The search covered Scopus, IEEE Xplore and the Web of Science Core Collection, in the title, the abstract and the keywords, for journal and conference articles in English published from 2020 onwards. The strings stand in `STRINGS.txt`.

| Source | Records exported |
|---|---|
| Scopus, advanced search | 5,101 |
| IEEE Xplore, two strings, because the database limits the number of terms | 6,566 |
| Web of Science Core Collection, topic | 3,136 |
| Records of earlier searches of the same databases that this search did not return | 27 |

The size of every export was compared with the number of results shown by the database. IEEE Xplore also compares text outside the title, the abstract and the keywords; 2,224 records that did not match the complete string in these fields were removed. 6,723 duplicates and 87 items that are not research papers were removed as well.

Six versions of the string and their combination were tested on 88 designs that were known to be relevant (`VALIDATION.json`). The chosen version matched 86 of them; the other two do not name a blockchain in the title, the abstract or the keywords. `RECORDS.csv` lists the records with their bibliographic data; abstracts and keywords are not included because of the terms of the databases.
