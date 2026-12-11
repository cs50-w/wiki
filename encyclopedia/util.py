import re

from django.core.files.base import ContentFile
from django.core.files.storage import default_storage


def list_entries():
    """
    Returns a list of all names of encyclopedia entries.
    """
    _, filenames = default_storage.listdir("entries")
    return list(sorted(re.sub(r"\.md$", "", filename)
                for filename in filenames if filename.endswith(".md")))


def save_entry(title, content):
    """
    Saves an encyclopedia entry, given its title and Markdown
    content. If an existing entry with the same title already exists,
    it is replaced.
    """
    filename = f"entries/{title}.md"
    if default_storage.exists(filename):
        default_storage.delete(filename)
    default_storage.save(filename, ContentFile(content))


def get_entry(title):
    """
    Retrieves an encyclopedia entry by its title. If no such
    entry exists, the function returns None.
    """
    try:
        f = default_storage.open(f"entries/{title}.md")
        return f.read().decode("utf-8")
    except FileNotFoundError:
        return None

def entry_exists(title, case_sensitive=True):
    """
    Checks if an encyclopedia entry exists by its title.
    If case_sensitive is True, the check is case-sensitive.
    If case_sensitive is False, the check is case-insensitive.
    Returns True if the entry exists, False otherwise.
    """
    entries = list_entries()
    if case_sensitive:
        return title in entries
    else:
        return title.lower() in (entry.lower() for entry in entries)


def delete_entry(title):
    """
    Deletes an encyclopedia entry by its title. If no such
    entry exists, the function does nothing.
    """
    filename = f"entries/{title}.md"
    if default_storage.exists(filename):
        default_storage.delete(filename)
    else:
        raise FileNotFoundError(f"File '{filename}' does not exist and cannot be deleted.") 
