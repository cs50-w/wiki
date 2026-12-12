import logging
import random

import markdown2
from django import forms
from django.contrib import messages
from django.core.validators import RegexValidator
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from . import util

logger = logging.getLogger(__name__)


# --------------------------------------------------------------------------
# Forms
# --------------------------------------------------------------------------

title_validator = RegexValidator(
    r"^[\w\s\-]+$",
    "Titles may only contain letters, numbers, spaces and hyphens.",
)


class SearchForm(forms.Form):
    query = forms.CharField(
        label="",
        widget=forms.TextInput(attrs={
            "class": "search",
            "placeholder": "Search Encyclopedia",
        }),
    )


class CreateEntryForm(forms.Form):
    title = forms.CharField(
        label="Title",
        max_length=100,
        validators=[title_validator],
        widget=forms.TextInput(attrs={
            "class": "form-control",
            "placeholder": "Title",
        }),
    )
    content = forms.CharField(
        label="Content",
        widget=forms.Textarea(attrs={
            "class": "form-control",
            "placeholder": "Content (use markdown syntax)",
        }),
    )


class EditEntryForm(CreateEntryForm):
    """Same fields as CreateEntryForm, but the title cannot be changed."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # A disabled field ignores POSTed data and uses `initial` instead,
        # so callers must always pass initial={"title": ...}.
        self.fields["title"].disabled = True


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------

def find_title(title):
    """Return the stored title matching `title` (case-insensitive), or None."""
    wanted = title.strip().lower()
    for existing in util.list_entries():
        if existing.lower() == wanted:
            return existing
    return None


def render_page(request, template, context=None, status=200):
    """Render a template with the search form, which every page needs."""
    context = dict(context or {})
    context.setdefault("search_form", SearchForm())
    return render(request, template, context, status=status)


# --------------------------------------------------------------------------
# Views
# --------------------------------------------------------------------------

def index(request):
    entries = util.list_entries()

    if request.method == "POST":
        form = SearchForm(request.POST)
        if form.is_valid():
            query = form.cleaned_data["query"].strip()
            query_lower = query.lower()

            matches = []
            for title in entries:
                if title.lower() == query_lower:
                    return redirect("encyclopedia:entry", title)
                if query_lower in title.lower():
                    matches.append(title)

            return render_page(request, "encyclopedia/search_results.html", {
                "query": query,
                "matching_entries": matches,
            })

        # Empty or invalid search: fall back to the index, keeping the errors.
        return render_page(request, "encyclopedia/index.html", {
            "entries": entries,
            "search_form": form,
        })

    return render_page(request, "encyclopedia/index.html", {"entries": entries})


def entry(request, entry_title):
    title = find_title(entry_title)
    if title is None:
        messages.error(request, f"Entry [{entry_title}] does not exist.")
        return redirect("encyclopedia:index")

    # Send /wiki/python to /wiki/Python so the URL shows the real title.
    if title != entry_title:
        return redirect("encyclopedia:entry", title)

    entry_markdown = util.get_entry(title)
    # safe_mode="escape" stops raw HTML/<script> in an entry from running.
    entry_html = markdown2.markdown(entry_markdown, safe_mode="escape")

    return render_page(request, "encyclopedia/entry.html", {
        "entry_title": title,
        "entry_html": entry_html,
    })


def create_entry(request):
    if request.method == "POST":
        form = CreateEntryForm(request.POST)
        if form.is_valid():
            title = form.cleaned_data["title"]
            content = form.cleaned_data["content"]

            if find_title(title) is not None:
                form.add_error("title", f"An entry with the title [{title}] already exists.")
            else:
                try:
                    util.save_entry(title, content)
                except OSError:
                    logger.exception("Could not save entry %r", title)
                    form.add_error(None, "The entry could not be saved. Please try again.")
                else:
                    messages.success(request, f"Entry created successfully: [{title}]")
                    return redirect("encyclopedia:entry", title)
    else:
        form = CreateEntryForm()

    return render_page(request, "encyclopedia/create_entry.html", {
        "create_entry_form": form,
    })


def edit_entry(request, entry_title):
    title = find_title(entry_title)
    if title is None:
        messages.error(request, f"Entry [{entry_title}] does not exist.")
        return redirect("encyclopedia:index")

    if request.method == "POST":
        form = EditEntryForm(request.POST, initial={"title": title})
        if form.is_valid():
            try:
                util.save_entry(title, form.cleaned_data["content"])
            except OSError:
                logger.exception("Could not update entry %r", title)
                form.add_error(None, "The entry could not be saved. Please try again.")
            else:
                messages.success(request, f"Entry updated successfully: [{title}]")
                return redirect("encyclopedia:entry", title)
    else:
        form = EditEntryForm(initial={
            "title": title,
            "content": util.get_entry(title),
        })

    return render_page(request, "encyclopedia/edit_entry.html", {
        "edit_entry_form": form, "entry_title": title,
    })


def random_entry(request):
    entries = util.list_entries()
    if not entries:
        messages.error(request, "The encyclopedia has no entries yet.")
        return redirect("encyclopedia:index")
    return redirect("encyclopedia:entry", random.choice(entries))


@require_POST
def delete_entry(request, entry_title):
    title = find_title(entry_title)
    if title is None:
        messages.error(request, f"Entry [{entry_title}] does not exist.")
        return redirect("encyclopedia:index")

    try:
        util.delete_entry(title)
    except OSError:
        logger.exception("Could not delete entry %r", title)
        messages.error(request, f"Could not delete [{title}].")
    else:
        messages.success(request, f"Entry deleted successfully: [{title}]")

    return redirect("encyclopedia:index")