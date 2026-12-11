from django.urls import path

from . import views

app_name = "encyclopedia"

urlpatterns = [
    path("", views.index, name="index"),
    path("wiki/<str:entry_title>", views.entry, name="entry"),
    path("wiki/<str:entry_title>/edit/", views.edit_entry, name="edit"),
    path("wiki/<str:entry_title>/delete/", views.delete_entry, name="delete"),
    path("create/", views.create_entry, name="create"),
    path("random/", views.random_entry, name="random"),
 ]
