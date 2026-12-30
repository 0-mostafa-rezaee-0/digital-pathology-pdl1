from pdl1score.cli import main


def test_scores_a_table(tmp_path, capsys):
    f = tmp_path / "cells.csv"
    f.write_text("x,y,type,pdl1,area\n" + "1,1,tumour,1,80\n" * 2 + "1,1,tumor,0,80\n" * 98 + "2,2,immune,1,40\n" * 8 + "2,2,other,0,50\n")
    assert main([str(f)]) == 0
    out = capsys.readouterr().out
    assert "TPS           2.00%" in out and "CPS           10.00" in out and "not adequate" not in out
    assert main([str(f), "--deff", "8"]) == 0


def test_refuses_bad_tables_in_words(tmp_path, capsys):
    f = tmp_path / "cells.csv"
    for text, word in (("a,b\n1,2\n", "missing column"), ("type,pdl1\nalien,1\n", "row 2"), ("type,pdl1\ntumour,perhaps\n", "pdl1 must be")):
        f.write_text(text)
        assert main([str(f)]) == 2
        assert word in capsys.readouterr().err
    assert main([str(tmp_path / "none.csv")]) == 2
    f.write_text("type,pdl1\nimmune,1\n")
    assert main([str(f)]) == 0 and "No tumour cells" in capsys.readouterr().out
