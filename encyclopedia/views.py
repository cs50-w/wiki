from asyncio.log import logger

from django.http import HttpResponseRedirect
from django.shortcuts import redirect, render
from django import forms
from django.urls import reverse
from django.contrib import messages 
from django.views.generic import edit
import markdown2
import random

from . import util

class search_form(forms.Form):
    query = forms.CharField(widget=forms.TextInput(attrs={'class': 'search', 'placeholder': 'Search Encyclopedia'}), label='')

class create_entry_form(forms.Form):
    title = forms.CharField(
        widget=forms.TextInput(attrs={
            'class': 'form-control', 
            'placeholder': 'Title'
            }), 
        label='Title')
    content = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'form-control', 
            'placeholder': 'Content (use markdown syntax)'}),
        label='Content')  
    
class edit_entry_form(forms.Form):
    title = forms.CharField(
        widget=forms.TextInput(attrs={
            'class': 'form-control', 
            'placeholder': 'Title'
            }), 
        label='Title',
        disabled=True)
    content = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'form-control', 
            'placeholder': 'Content (use markdown syntax)'}),
        label='Content')  

def index(request):
    list_entries = util.list_entries()
    if request.method == "POST":
        form = search_form(request.POST)
        if form.is_valid():
            query = form.cleaned_data['query']
            query_normalized = query.lower().strip()
            matching_entries = []
            for a_entry in list_entries:
                a_entry_normalized = a_entry.lower().strip()
                if query_normalized == a_entry_normalized:
                    return HttpResponseRedirect(reverse("encyclopedia:entry", args=[a_entry])) 
                elif query_normalized in a_entry_normalized:
                    matching_entries.append(a_entry)
                    
            return render(request, "encyclopedia/search_results.html", {
                "query": query,
                "matching_entries": matching_entries,
                "search_form": search_form()
            })
    else:
        return render(request, "encyclopedia/index.html", {
            "entries": list_entries,
            "search_form": search_form()
        })

def entry(request, entry_title):
    entry_markdown = util.get_entry(entry_title)
    if entry_markdown is None:
        return render(request, "encyclopedia/MsgErrorPageNotFound.html", {
            "entry_title": entry_title,
            "search_form": search_form()
        })
    else:
        entry_html   = markdown2.markdown(entry_markdown)
        return render(request, "encyclopedia/entry.html", {
            "entry_title": entry_title,
            "entry_html": entry_html,
            "search_form": search_form()
        })  

def create_entry(request):
    if request.method == "POST":
        try :
            if request.POST.get("action") == "create":
                form = create_entry_form(request.POST)
                if form.is_valid():
                    title = form.cleaned_data['title']
                    content = form.cleaned_data['content']
                    if util.get_entry(title) is not None:
                        messages.error(request, f"An entry with the title [{title}] already exists.")
                        return render(request, "encyclopedia/create_entry.html", {
                                    "create_entry_form": form,
                                    "search_form": search_form()
                        })
                    else:
                        util.save_entry(title, content)
                        messages.success(request, f"Entry created successfully: [{title}]")
                        return HttpResponseRedirect(reverse("encyclopedia:entry", args=[title]))
        except Exception as e:
            #logger.exception("Unexpected error while saving item")
            messages.error(request, f"An unexpected error occurred: {e}  REQUEST IS { request}")

        return HttpResponseRedirect(reverse("encyclopedia:index"))
    else:
        return render(request, "encyclopedia/create_entry.html", {
            "create_entry_form": create_entry_form(),
            "search_form": search_form()
        })


def edit_entry(request, entry_title):
    if request.method == "POST":
        try :
            if request.POST.get("action") == "save":
                form = edit_entry_form(request.POST)#, initial={'title': entry_title})
                if form.is_valid():
                    title = form.cleaned_data['title']
                    content = form.cleaned_data['content']  
                    util.save_entry(title, content)
                    messages.success(request, f"Entry updated successfully: [{title}]")
                    return HttpResponseRedirect(reverse("encyclopedia:entry", args=[title]))
                else:
                    print("POST data:", request.POST)
                    print("Errors:", form.errors.as_json())
                    #messages.error(request, "Invalid form data.")
                    return render(request, "encyclopedia/edit_entry.html", {
                        "edit_entry_form": form,
                        "search_form": search_form()
            })

            else:
                raise Exception(f"Invalid action : [{request.POST.get('action')}] {entry_title}")   
        except Exception as e:
            #logger.exception("Unexpected error while saving item")
            messages.error(request, f"An unexpected error occurred:\n{e}\nREQUEST is : [{request}]")

        return HttpResponseRedirect(reverse("encyclopedia:index"))
    else:
        entry_markdown = util.get_entry(entry_title)
        if entry_markdown is None:
            messages.error(request, f"Entry [{entry_title}] does not exist.")
            return HttpResponseRedirect(reverse("encyclopedia:index"))
        else :
            form = edit_entry_form(initial={'title': entry_title, 'content': entry_markdown})
            return render(request, "encyclopedia/edit_entry.html", {
                "edit_entry_form": form,
                "search_form": search_form()
            })

def random_entry(request):
    listOfEntries = util.list_entries()
    n = random.randint(0,len(listOfEntries)-1)
    return entry(request, listOfEntries[n])