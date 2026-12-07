"""alto/build/slim.py: comments and indentation out of a page's inline blocks, nothing else."""
from alto.build.slim import slim_page


def one(js):
    return slim_page(f"<script>{js}</script>")[8:-9]


def test_comments_and_indentation_go():
    assert one("\n  var a = 1; // note\n  /* c */ var b = 2;\n\n    f(a,\n      b)\n") == "var a = 1;\nvar b = 2;\nf(a,\nb)\n"


def test_literals_are_untouched():
    src = "var u='//x /* y */', r=/a\\/\\/b[/]/g, t=`  // z\n   ${ {a:1}.a } /* q */\n  ${b}`;"
    assert one(src) == src


def test_newline_kept_where_a_comment_hid_one():
    assert one("return /* a\nb */ x") == "return\nx"       # a block comment holding a newline is a newline
    assert one("a\n// c\nb") == "a\nb"


def test_division_is_not_a_regex():
    assert one("x = a / 2 // half\n+ b / 3") == "x = a / 2\n+ b / 3"


def test_unlexable_block_is_left_alone():
    src = "var s = 'open // not closed\n"
    assert one(src) == src
    assert slim_page("<script>/* never closed</script>") == "<script>/* never closed</script>"


def test_data_and_external_scripts_skipped():
    for tag in ('<script type="application/json">', '<script src="a.js">'):
        s = f"{tag}  // c\n  x</script>"
        assert slim_page(s) == s


def test_css_comments_and_indent():
    assert slim_page("<style>\n  /* c */\n  a { content: '/* k */'; }\n</style>") == "<style>a { content: '/* k */'; }\n</style>"
