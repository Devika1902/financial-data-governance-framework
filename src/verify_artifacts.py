"""Check exported governance workbooks against the local registers."""
from openpyxl import load_workbook
from .pipeline import ROOT, connect

def verify():
    files={"data_dictionary":"inventory","business_glossary":"glossary",
           "cde_register":"cde_register","raci_matrix":"raci","data_lineage":"lineage"}
    with connect() as conn:
        for filename,table in files.items():
            book=load_workbook(ROOT/"governance"/f"{filename}.xlsx",read_only=True,data_only=True)
            count=sum(1 for _ in book["Register"].values)-1
            expected=conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            assert count==expected, (filename,count,expected)
            book.close()
        book=load_workbook(ROOT/"governance/data_ownership.xlsx",read_only=True,data_only=True)
        assert sum(1 for _ in book["Register"].values)-1==conn.execute("SELECT COUNT(*) FROM cde_register").fetchone()[0]
        book.close()
        book=load_workbook(ROOT/"reports/performance_benchmark.xlsx",read_only=True)
        assert book["Register"]["B7"].value=="=(B3-B4)*B5"
        assert book["Register"]["B8"].value=="=B7*B6"
        book.close()
    return len(files)+2

if __name__=="__main__":
    print(f"Verified {verify()} workbooks")
