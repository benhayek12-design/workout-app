# Put the PDF books here

1. Copy each PDF into this folder.
2. Change its file name to the name in this table.
3. Open `shared/books.csv` and correct the edition if it is different.
4. Install the PDF reader once: `pip install pypdf`

| Book | File name |
|---|---|
| Exercise Technique Manual for Resistance Training | `nsca-technique.pdf` |
| Strength Training Anatomy (Delavier) | `delavier.pdf` |
| NSCA's Essentials of Personal Training | `nsca-essentials.pdf` |
| Encyclopedia of Muscle & Strength (Stoppani) | `stoppani.pdf` |
| Bodyweight Strength Training Anatomy (Contreras) | `contreras.pdf` |

You can start with only one book. The script skips a book that is not here.
To add another book, add a row to `shared/books.csv`.

Keep these files private. The `.gitignore` file stops Git from uploading them to GitHub.
