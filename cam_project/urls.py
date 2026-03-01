# -*- coding: utf-8 -*-
"""
Created on Thu Oct 16 22:18:01 2025

@author: angel
"""

# cam_project/urls.py

from django.contrib import admin
from django.urls import path, include
from camera_app import views

urlpatterns = [
		path('', views.index, name='index'),
    path('admin/', admin.site.urls),
    # Incluye las URLs de nuestra camera_app en la raíz del sitio
    path('', include('camera_app.urls')),
		path('get_data/', views.get_data, name='get_data'),
]