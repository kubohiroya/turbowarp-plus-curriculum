"""図書室の記録 v1。Python 3.12 の標準機能のみで実行。元のファイルには書き込みません。"""
import csv
import io
import sqlite3
import sys
from pathlib import Path

# 固定版のCSVをサイト生成時にここへ埋め込む。
BOOKS = None
LOANS = None


def read(text, name):
    if text is None:
        text = Path(__file__).with_name(name).read_text(encoding='utf-8')
    return list(csv.DictReader(io.StringIO(text)))


def load(db):
    db.executescript("""
        PRAGMA foreign_keys=ON;
        CREATE TABLE books(book TEXT PRIMARY KEY NOT NULL, title TEXT NOT NULL,
                           pages INTEGER NOT NULL CHECK(pages>0));
        CREATE TABLE loans(loan TEXT PRIMARY KEY NOT NULL, book TEXT NOT NULL REFERENCES books(book),
                           days INTEGER CHECK(days>=0));
    """)
    db.executemany("INSERT INTO books VALUES(?,?,?)",
                   [(r['book'],r['title'],int(r['pages'])) for r in read(BOOKS,'books.csv')])
    db.executemany("INSERT INTO loans VALUES(?,?,?)",
                   [(r['loan'],r['book'].strip().upper(),int(r['days']) if r['days'] else None)
                    for r in read(LOANS,'loans.csv')])


def counts(db):
    return db.execute("SELECT count(*),count(days),sum(days) FROM loans WHERE book='B2'").fetchone()


def trial(db, loan, book):
    db.execute('BEGIN')
    try:
        db.execute("UPDATE loans SET days=5 WHERE loan='L10'")
        db.execute("INSERT INTO loans VALUES(?,?,2)",(loan,book))
        db.execute('COMMIT')
        return 'COMMIT'
    except sqlite3.IntegrityError as error:
        db.execute('ROLLBACK')
        return 'ROLLBACK '+error.sqlite_errorname


def main():
    print('Python',sys.version.split()[0],'SQLite',sqlite3.sqlite_version)
    db = sqlite3.connect(':memory:',isolation_level=None)
    try:
        load(db)
        print('B2（件数、既知、合計）',counts(db))
        for loan,book in [('L02','B2'),('L11','B9'),('L11','B2')]:
            print(loan,book,trial(db,loan,book),counts(db))
        query = "SELECT loan FROM loans WHERE book='B2' ORDER BY loan"
        print(query)
        for stage in ['追加索引なし','追加索引あり']:
            if stage=='追加索引あり':
                db.execute('CREATE INDEX by_book ON loans(book,loan)')
            print(stage, db.execute('EXPLAIN QUERY PLAN '+query).fetchall())
            print('結果',db.execute(query).fetchall())
    finally:
        db.close()


if __name__=='__main__':
    main()
