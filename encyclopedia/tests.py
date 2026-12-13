"""
Tests for the encyclopedia app.

Run with:  python manage.py test encyclopedia

Every test runs against a temporary folder of entries, so your real
entries/ folder is never read or changed.
"""
import shutil
import tempfile

from django.test import TestCase, override_settings
from django.urls import reverse

from . import util


class WikiTestCase(TestCase):
    """Base class: points default_storage at a fresh temp folder per test."""

    def setUp(self):
        self.media_root = tempfile.mkdtemp()
        self.override = override_settings(MEDIA_ROOT=self.media_root)
        self.override.enable()
        util.save_entry("Python", "# Python\n\nPython is a **programming language**.")
        util.save_entry("Django", "# Django\n\nA web framework.")

    def tearDown(self):
        self.override.disable()
        shutil.rmtree(self.media_root, ignore_errors=True)


# --------------------------------------------------------------------------
# util.py
# --------------------------------------------------------------------------

class UtilTests(WikiTestCase):

    def test_list_entries_sorted_ignoring_case(self):
        util.save_entry("apple", "x")
        self.assertEqual(util.list_entries(), ["apple", "Django", "Python"])

    def test_get_missing_entry_returns_none(self):
        self.assertIsNone(util.get_entry("Nope"))

    def test_save_normalises_line_endings(self):
        util.save_entry("Lines", "a\r\nb")
        self.assertEqual(util.get_entry("Lines"), "a\nb")

    def test_save_keeps_accents(self):
        util.save_entry("Accents", "café à Montréal")
        self.assertEqual(util.get_entry("Accents"), "café à Montréal")

    def test_delete_missing_entry_raises(self):
        with self.assertRaises(FileNotFoundError):
            util.delete_entry("Nope")


# --------------------------------------------------------------------------
# Index and entry pages
# --------------------------------------------------------------------------

class IndexTests(WikiTestCase):

    def test_index_lists_all_entries_with_links(self):
        response = self.client.get(reverse("encyclopedia:index"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["entries"], ["Django", "Python"])
        self.assertContains(response, 'href="/wiki/Python"')


class EntryTests(WikiTestCase):

    def test_entry_renders_markdown_as_html(self):
        response = self.client.get(reverse("encyclopedia:entry", args=["Python"]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "<strong>programming language</strong>", html=True)

    def test_lowercase_url_redirects_to_real_title(self):
        response = self.client.get("/wiki/python")
        self.assertRedirects(response, "/wiki/Python")

    def test_missing_entry_shows_error(self):
        # Matches the current behaviour (redirect + error message).
        # If you switch to a real 404 page, change this to:
        #   self.assertEqual(response.status_code, 404)
        response = self.client.get("/wiki/Nope", follow=True)
        self.assertContains(response, "Entry [Nope] does not exist.")

    def test_raw_html_in_entry_is_escaped(self):
        util.save_entry("Evil", "<script>alert('x')</script>")
        response = self.client.get("/wiki/Evil")
        self.assertNotContains(response, "<script>alert")

    def test_entry_page_title(self):
        response = self.client.get("/wiki/Python")
        self.assertContains(response, "<title>Python</title>", html=True)


# --------------------------------------------------------------------------
# Search
# --------------------------------------------------------------------------

class SearchTests(WikiTestCase):

    def search(self, query):
        # Search currently POSTs to the index. If you switch to GET ?q=,
        # change this one helper.
        return self.client.post(reverse("encyclopedia:index"), {"query": query})

    def test_exact_match_redirects_to_entry(self):
        self.assertRedirects(self.search("Python"), "/wiki/Python")

    def test_exact_match_ignores_case(self):
        self.assertRedirects(self.search("pYtHoN"), "/wiki/Python")

    def test_partial_match_lists_results(self):
        response = self.search("o")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["matching_entries"], ["Django", "Python"])

    def test_no_match_shows_empty_results(self):
        response = self.search("zzz")
        self.assertEqual(response.context["matching_entries"], [])
        self.assertContains(response, "No pages contain")


# --------------------------------------------------------------------------
# Create
# --------------------------------------------------------------------------

class CreateTests(WikiTestCase):

    url = reverse("encyclopedia:create")

    def test_create_page_loads(self):
        self.assertEqual(self.client.get(self.url).status_code, 200)

    def test_create_saves_and_redirects(self):
        response = self.client.post(self.url, {"title": "Git", "content": "# Git"})
        self.assertRedirects(response, "/wiki/Git")
        self.assertEqual(util.get_entry("Git"), "# Git")

    def test_duplicate_title_is_refused_ignoring_case(self):
        response = self.client.post(self.url, {"title": "python", "content": "x"})
        self.assertEqual(response.status_code, 200)
        self.assertFormError(
            response.context["create_entry_form"], "title",
            "An entry with the title [python] already exists.",
        )
        # The original entry is untouched.
        self.assertIn("programming language", util.get_entry("Python"))

    def test_title_with_slash_is_refused(self):
        response = self.client.post(self.url, {"title": "../evil", "content": "x"})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["create_entry_form"].errors["title"])
        self.assertEqual(util.list_entries(), ["Django", "Python"])

    def test_empty_content_is_refused(self):
        response = self.client.post(self.url, {"title": "Empty", "content": ""})
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(util.get_entry("Empty"))

    def test_create_page_has_a_title(self):
        response = self.client.get(self.url)
        self.assertNotContains(response, "<title></title>")

    def test_labels_are_not_nested(self):
        response = self.client.get(self.url)
        self.assertNotContains(response, '<label for="id_title" class="form-label"><label')


# --------------------------------------------------------------------------
# Edit
# --------------------------------------------------------------------------

class EditTests(WikiTestCase):

    url = reverse("encyclopedia:edit", args=["Python"])

    def test_edit_form_is_prefilled(self):
        response = self.client.get(self.url)
        form = response.context["edit_entry_form"]
        self.assertEqual(form.initial["title"], "Python")
        self.assertIn("programming language", form.initial["content"])

    def test_edit_saves_and_redirects(self):
        response = self.client.post(self.url, {"content": "New text"})
        self.assertRedirects(response, "/wiki/Python")
        self.assertEqual(util.get_entry("Python"), "New text")

    def test_title_cannot_be_changed(self):
        self.client.post(self.url, {"title": "Hacked", "content": "New text"})
        self.assertIsNone(util.get_entry("Hacked"))
        self.assertEqual(util.get_entry("Python"), "New text")

    def test_edit_missing_entry_redirects_home(self):
        response = self.client.get(reverse("encyclopedia:edit", args=["Nope"]))
        self.assertRedirects(response, reverse("encyclopedia:index"))

    def test_edit_page_has_a_title(self):
        response = self.client.get(self.url)
        self.assertNotContains(response, "<title></title>")


# --------------------------------------------------------------------------
# Random and delete
# --------------------------------------------------------------------------

class RandomTests(WikiTestCase):

    def test_random_redirects_to_an_existing_entry(self):
        response = self.client.get(reverse("encyclopedia:random"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(response["Location"], ["/wiki/Django", "/wiki/Python"])

    def test_random_with_no_entries_goes_home(self):
        util.delete_entry("Python")
        util.delete_entry("Django")
        response = self.client.get(reverse("encyclopedia:random"))
        self.assertRedirects(response, reverse("encyclopedia:index"))


class DeleteTests(WikiTestCase):

    url = reverse("encyclopedia:delete", args=["Python"])

    def test_get_is_not_allowed(self):
        self.assertEqual(self.client.get(self.url).status_code, 405)
        self.assertIsNotNone(util.get_entry("Python"))

    def test_post_deletes_and_redirects(self):
        response = self.client.post(self.url)
        self.assertRedirects(response, reverse("encyclopedia:index"))
        self.assertIsNone(util.get_entry("Python"))
