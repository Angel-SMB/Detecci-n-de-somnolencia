# -*- coding: utf-8 -*-
"""
Created on Thu Oct 16 22:16:44 2025

@author: angel
"""

# camera_app/urls.py

from django.urls import path
from . import views

urlpatterns = [
    # Ruta para la página principal que muestra el video
    path('', views.index, name='index'),
    # Ruta de donde el tag <img> obtendrá el stream de video
    path('video_feed/', views.video_feed, name='video_feed'),
]