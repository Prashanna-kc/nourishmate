from django.urls import path
from . import views
urlpatterns=[
path('',views.dashboard,name='dashboard'),path('signup/',views.signup,name='signup'),
path('garden/',views.garden,name='garden'),path('settings/',views.settings_view,name='settings'),
path('companion/',views.chat,name='chat'),path('companion/send/',views.chat_send,name='chat_send'),path('companion/clear/',views.clear_chat,name='clear_chat'),
path('notifications/',views.notifications,name='notifications'),path('robot/',views.robot,name='robot'),
path('api/robot/status/',views.robot_status,name='robot_status'),path('api/robot/event/',views.robot_event,name='robot_event'),
path('reminders/<int:pk>/complete/',views.complete,name='complete'),
path('care/<str:kind>/',views.listing,name='listing'),path('care/<str:kind>/new/',views.edit,name='new'),
path('care/<str:kind>/<int:pk>/edit/',views.edit,name='edit'),path('care/<str:kind>/<int:pk>/delete/',views.delete,name='delete')]
