from django.shortcuts import render
from django import forms
import markdown2

from . import util

class searchForm(forms.Form):
    item = forms.CharField(widget=forms.TextInput(attrs={'class': 'search', 'placeholder': 'Search Encyclopedia'}), label='')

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

def search(request):
    if request.method == "POST":
        query = request.POST.get("q", "")
        entries = util.list_entries()
        matching_entries = [entry for entry in entries if query.lower() in entry.lower()]
        
        return render(request, "encyclopedia/search_results.html", {
                "query": query,
                "matching_entries": matching_entries
            })
    else:
        return render(request, "encyclopedia/search_results.html", {
            "query": "z",
            "matching_entries": []
        })