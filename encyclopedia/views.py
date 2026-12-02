from django.shortcuts import render
import markdown2

from . import util


def index(request):
    return render(request, "encyclopedia/index.html", {
        "entries": util.list_entries()
    })

def entry(request, entry_title):
    entry_markdown = util.get_entry(entry_title)
    if entry_markdown is None:
        return render(request, "encyclopedia/MsgErrorPageNotFound.html", {
            "entry_title": entry_title
        })
    else:
        entry_html   = markdown2.markdown(entry_markdown)
        print(entry_markdown)
        print(entry_html)
        return render(request, "encyclopedia/entry.html", {
            "entry_title": entry_title,
            "entry_html": entry_html
        })  
