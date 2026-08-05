from django.urls import path,include
from .import views
from django.contrib.auth.views import LoginView
from .views import score_view


urlpatterns = [
    path('',views.loginpage,name='login'),
    path('register/',views.registerpage,name='register'),
    path('home/',views.home,name='home'),
    path('detect/', views.detect_frame),
    path('submit_answer/', views.submit_answer, name='submit_answer'),
    path('get_questions/', views.fetch_questions, name='get_questions'),
    path('score/', score_view, name='score'),
    path('save_answersheet/', views.save_answersheet, name='save_answersheet'),
    path('answersheet/', views.answersheet, name='answersheet'),


    path('logout/',views.logout,name='logout')
    
]