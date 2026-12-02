from django.shortcuts import render

from . import util


def index(request):
    return render(request, "encyclopedia/index.html", {
        "entries": util.list_entries()
    })

def entry(request, entry_title):
    entry_content = util.get_entry(entry_title)
    if entry_content is None:
        return render(request, "encyclopedia/MsgErrorPageNotFound.html", {
            "entry_title": entry_title
        })
    else:
        return render(request, "encyclopedia/entry.html", {
            "entry_title": entry_title,
            "entry_content": entry_content
        })  
