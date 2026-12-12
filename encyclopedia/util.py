from django.core.files.base import ContentFile
from django.core.files.storage import default_storage


def list_entries():
    """
    Return the titles of all encyclopedia entries, sorted alphabetically
    (ignoring case).
    """
    _, filenames = default_storage.listdir("entries")
    titles = (name.removesuffix(".md") for name in filenames if name.endswith(".md"))
    return sorted(titles, key=str.lower)


def save_entry(title, content):
    """
    Save an encyclopedia entry, given its title and Markdown content.
    If an entry with the same title already exists, it is replaced.
    """
    filename = f"entries/{title}.md"
    # Browsers send textarea line breaks as \r\n; store plain \n so
    # Windows doesn't add an extra blank line on every edit.
    content = content.replace("\r\n", "\n")
    if default_storage.exists(filename):
        default_storage.delete(filename)
    # Save as UTF-8 bytes so accents (é, à, ...) read back correctly on any OS.
    default_storage.save(filename, ContentFile(content.encode("utf-8")))


def get_entry(title):
    """
    Return an encyclopedia entry's Markdown content by its title,
    or None if no such entry exists.
    """
    try:
        with default_storage.open(f"entries/{title}.md") as f:
            return f.read().decode("utf-8")
    except FileNotFoundError:
        return None


def delete_entry(title):
    """
    Delete an encyclopedia entry by its title.
    Raises FileNotFoundError if no such entry exists.
    """
    filename = f"entries/{title}.md"
    if not default_storage.exists(filename):
        raise FileNotFoundError(f"Entry file '{filename}' does not exist.")
    default_storage.delete(filename)