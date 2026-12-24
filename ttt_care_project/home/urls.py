from django.urls import path
from django.contrib.auth.views import LogoutView
from django.conf import settings
from django.conf.urls.static import static
from . import views

urlpatterns = [
    path('', views.home_view, name='home'),
    path('login/', views.login_view, name='login'),
    path('logout/', LogoutView.as_view(next_page='home'), name='logout'),
    path('register/', views.register_view, name='register'),
    path('verify-otp/', views.verify_otp_view, name='verify_otp'),
    path('set-password/', views.set_password_view, name='set_password'),
    path('forgot-password/', views.forgot_password_view, name='forgot_password'),
    path('verify-reset-otp/', views.verify_reset_otp_view, name='verify_reset_otp'),
    path('reset-new-password/', views.reset_new_password_view, name='reset_new_password'),
    path('edit-profile/', views.edit_profile_view, name='edit_profile'),
    path('process-payment/', views.process_payment, name='process_payment'),
    path('checkout/', views.checkout_view, name='checkout'),
    path('about/', views.about_view, name='about'),
    path('news/', views.news_view, name='news'),
    path('contact/', views.contact_view, name='contact'),
    path('success-stories/', views.success_stories_view, name='success_stories'),
    path('faq/', views.faq_view, name='faq'),
    path('care-plans/', views.care_plans_view, name='care_plans'),
    path('our-mission/', views.our_mission_view, name='our_mission'),
    path('aged-care/', views.aged_care_view, name='aged_care'),
    path('skilled-nursing/', views.skilled_nursing_view, name='skilled_nursing'),
    path('post-surgery/', views.post_surgery_view, name='post_surgery'),
    path('disability-support/', views.disability_support_view, name='disability_support'),
    path('dementia-care/', views.dementia_care_view, name='dementia_care'),
    path('hospital-companion/', views.hospital_companion_view, name='hospital_companion'),
    path('in-home-community-care/', views.in_home_community_care_view, name='in_home_community_care'),
    path('respite-care/', views.respite_care_view, name='respite_care'),
    path('emergency-support/', views.emergency_support_view, name='emergency_support'),
    path('api/faq-chat/', views.faq_chat_api, name='faq_chat_api'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)