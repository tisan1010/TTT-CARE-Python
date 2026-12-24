import json
import os
from pathlib import Path
import random
import stripe
from django.conf import settings
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.core.mail import send_mail
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.views.decorators.csrf import csrf_exempt
from google import genai
from google.genai import types
from .models import PaymentRecord, UserProfile

# Stripe API Key সেটআপ
stripe.api_key = settings.STRIPE_SECRET_KEY

# লোকাল runserver-এ .env ফাইল লোড করার সেফ ফলব্যাক
BASE_DIR = Path(__file__).resolve().parent.parent
ENV_PATH = BASE_DIR / '.env'
if ENV_PATH.exists():
  for line in ENV_PATH.read_text(encoding='utf-8').splitlines():
    line = line.strip()
    if line and not line.startswith('#') and '=' in line:
      key, value = line.split('=', 1)
      os.environ.setdefault(
          key.strip(), value.strip().strip('"').strip("'")
      )

TTT_CARE_SYSTEM_INSTRUCTION = """
You are the helpful AI Assistant for TTT CARE (elderly and clinical home care in Australia; 23 Crossen Street, Echuca, VIC 3564).
- For TTT CARE specifics: use www.tttcare.online, 24/7 phone +61 415 775 163, email connect@tttcare.info. Do not invent prices or policies.
- For general care tips, laws, news, or real-world facts: use Google Search and give accurate, up-to-date answers.
- Reply warmly in the user's language (English, Bengali, or Banglish).
"""


def _get_gemini_client() -> genai.Client:
  api_key = (
      os.environ.get('GEMINI_API_KEY')
      or getattr(settings, 'GEMINI_API_KEY', '')
      or ''
  ).strip()
  if not api_key:
    raise RuntimeError('GEMINI_API_KEY is missing.')
  return genai.Client(api_key=api_key)


@csrf_exempt
def faq_chat_api(request):
  if request.method != 'POST':
    return JsonResponse({'error': 'Only POST allowed'}, status=405)

  try:
    data = json.loads(request.body or '{}')
    user_message = (data.get('message') or '').strip()
    if not user_message:
      return JsonResponse({'reply': 'Please type a question.'}, status=400)

    client = _get_gemini_client()
    try:
      response = client.models.generate_content(
          model='gemini-3.5-flash-lite',
          contents=user_message,
          config=types.GenerateContentConfig(
              system_instruction=TTT_CARE_SYSTEM_INSTRUCTION,
              tools=[{'google_search': {}}],
              temperature=0.4,
          ),
      )
    except Exception:
      response = client.models.generate_content(
          model='gemini-3.5-flash-lite',
          contents=user_message,
          config=types.GenerateContentConfig(
              system_instruction=TTT_CARE_SYSTEM_INSTRUCTION,
              temperature=0.4,
          ),
      )
    return JsonResponse({'reply': response.text or 'No response generated.'})
  except Exception as e:
    print('GEMINI_ERROR:', repr(e))
    return JsonResponse(
        {'reply': f'Error: {type(e).__name__}: {e}'},
        status=500,
    )


def home_view(request):
  return render(request, 'index.html')


# চেকআউট পেজ রেন্ডার করার ফাংশন
def checkout_view(request):
  return render(request, 'checkout.html')


def register_view(request):
  if request.method == 'POST':
    email = request.POST.get('email')

    if User.objects.filter(email=email).exists():
      return render(
          request,
          'register.html',
          {'error': 'This email is already registered.'},
      )

    otp = random.randint(1000, 9999)

    request.session['reg_email'] = email
    request.session['reg_otp'] = otp

    subject = 'TTT CARE - Email Verification OTP'
    message = f'Your verification OTP code for TTT CARE is: {otp}'
    email_from = settings.EMAIL_HOST_USER
    recipient_list = [email]

    try:
      send_mail(subject, message, email_from, recipient_list)
    except Exception as e:
      return render(
          request,
          'register.html',
          {'error': 'Failed to send email. Check SMTP settings.'},
      )

    return redirect('verify_otp')

  return render(request, 'register.html')


def verify_otp_view(request):
  if request.method == 'POST':
    user_otp = request.POST.get('otp')
    saved_otp = request.session.get('reg_otp')

    if str(user_otp) == str(saved_otp):
      return redirect('set_password')
    else:
      return render(
          request, 'verify_otp.html', {'error': 'Invalid OTP. Please try again.'}
      )

  return render(request, 'verify_otp.html')


def set_password_view(request):
  email = request.session.get('reg_email')
  if not email:
    return redirect('register')

  if request.method == 'POST':
    password = request.POST.get('password')
    confirm_password = request.POST.get('confirm_password')

    if password != confirm_password:
      return render(
          request, 'set_password.html', {'error': 'Passwords do not match.'}
      )

    username = email.split('@')[0]
    base_username = username
    counter = 1
    while User.objects.filter(username=username).exists():
      username = f'{base_username}{counter}'
      counter += 1

    user = User.objects.create_user(
        username=username, email=email, password=password
    )
    user.save()

    del request.session['reg_email']
    del request.session['reg_otp']

    login(request, user)
    return redirect('home')

  return render(request, 'set_password.html')


def login_view(request):
  if request.method == 'POST':
    username_or_email = request.POST.get('username')
    password = request.POST.get('password')

    user_obj = None
    if '@' in username_or_email:
      try:
        user_obj = User.objects.get(email=username_or_email)
        username_or_email = user_obj.username
      except User.DoesNotExist:
        pass

    user = authenticate(
        request, username=username_or_email, password=password
    )

    if user is not None:
      login(request, user)
      return redirect('home')
    else:
      return render(
          request,
          'login.html',
          {'error': 'Invalid username/email or password.'},
      )

  return render(request, 'login.html')


def forgot_password_view(request):
  if request.method == 'POST':
    email = request.POST.get('email')

    if not User.objects.filter(email=email).exists():
      return render(
          request,
          'forgot_password.html',
          {'error': 'This email is not registered.'},
      )

    otp = random.randint(1000, 9999)
    request.session['reset_email'] = email
    request.session['reset_otp'] = otp

    subject = 'TTT CARE - Password Reset OTP'
    message = f'Your password reset OTP code is: {otp}'
    email_from = settings.EMAIL_HOST_USER

    try:
      send_mail(subject, message, email_from, [email])
    except Exception as e:
      return render(
          request, 'forgot_password.html', {'error': 'Failed to send email.'}
      )

    return redirect('verify_reset_otp')

  return render(request, 'forgot_password.html')


def verify_reset_otp_view(request):
  if request.method == 'POST':
    user_otp = request.POST.get('otp')
    saved_otp = request.session.get('reset_otp')

    if str(user_otp) == str(saved_otp):
      return redirect('reset_new_password')
    else:
      return render(
          request, 'verify_reset_otp.html', {'error': 'Invalid OTP.'}
      )

  return render(request, 'verify_reset_otp.html')


def reset_new_password_view(request):
  email = request.session.get('reset_email')
  if not email:
    return redirect('forgot_password')

  if request.method == 'POST':
    password = request.POST.get('password')
    confirm_password = request.POST.get('confirm_password')

    if password != confirm_password:
      return render(
          request,
          'reset_new_password.html',
          {'error': 'Passwords do not match.'},
      )

    try:
      user = User.objects.get(email=email)
      user.set_password(password)
      user.save()

      del request.session['reset_email']
      del request.session['reset_otp']

      return redirect('login')
    except User.DoesNotExist:
      return render(
          request, 'reset_new_password.html', {'error': 'User not found.'}
      )

  return render(request, 'reset_new_password.html')


@login_required
def edit_profile_view(request):
  profile, created = UserProfile.objects.get_or_create(user=request.user)

  if request.method == 'POST':
    new_username = request.POST.get('username')
    profile_picture = request.FILES.get('profile_picture')

    # ইউজারের নাম আপডেট করা
    if new_username:
      request.user.username = new_username
      request.user.save()

    # ইউজারের প্রোফাইল ছবি আপডেট করা
    if profile_picture:
      profile.profile_picture = profile_picture
      profile.save()

    # সেভ হওয়ার পর হোমে বা প্রফাইলে ফিরে যাওয়ার জন্য
    return redirect('home')

  return render(request, 'edit_profile.html')


# ==========================================
# TTT CARE - Stripe Payment Processing View
# এই ফাংশনটি কার্ডের পেমেন্ট রিসিভ করবে, ডাটাবেজে রেকর্ড জমাবে এবং অটো ইনভয়েস ইমেইল পাঠাবে
# ==========================================
def process_payment(request):
  if request.method == 'POST':
    try:
      data = json.loads(request.body)
      token = data.get('token')
      email = data.get('email')
      name = data.get('name')
      amount = int(
          float(data.get('amount')) * 100
      )  # সেন্ট বা পয়সায় রূপান্তর (AUD-এর জন্য)
      package_name = data.get('package_name')

      # ১. স্ট্রাইপ চার্জ তৈরি করা (কার্ড ও CVC ভ্যালিডেশনসহ)
      charge = stripe.Charge.create(
          amount=amount,
          currency='aud',
          source=token,
          description=f'Package Purchase: {package_name}',
          receipt_email=email,
      )

      # ২. ওয়েবসাইটের ডাটাবেজে পেমেন্টের রেকর্ড বা প্রমাণপত্র জমা রাখা
      PaymentRecord.objects.create(
          full_name=name,
          email=email,
          package_name=package_name,
          amount=float(amount) / 100,
          currency='AUD',
          stripe_charge_id=charge.id,
      )

      # ৩. ইউজারের কাছে অটোমেটিক ইনভয়েস ইমেইল পাঠানো
      subject = f'Payment Successful - TTT CARE Invoice #{charge.id}'
      message = (
          f'Hello {name},\n\n'
          f"Thank you for registering and purchasing the '{package_name}' package.\n"
          f'Amount Paid: A${float(amount) / 100}\n'
          f'Transaction ID: {charge.id}\n\n'
          f'We are here to provide the best care for you.\n\n'
          f'Best regards,\nTTT CARE Team'
      )

      send_mail(
          subject, message, settings.DEFAULT_FROM_EMAIL, [email], fail_silently=False
      )

      return JsonResponse({
          'status': 'success',
          'message': 'Payment successful and invoice sent!',
      })

    except stripe.error.StripeError as e:
      return JsonResponse({'status': 'error', 'message': str(e)})
    except Exception as ex:
      return JsonResponse({'status': 'error', 'message': str(ex)})

  return JsonResponse({'status': 'invalid_method'})


def about_view(request):
  return render(request, 'about.html')


def news_view(request):
  return render(request, 'news.html')


def contact_view(request):
  return render(request, 'contact.html')


def success_stories_view(request):
  return render(request, 'success_stories.html')


def faq_view(request):
  return render(request, 'faq.html')


def care_plans_view(request):
  return render(request, 'care_plans.html')


def our_mission_view(request):
  return render(request, 'our_mission.html')


def aged_care_view(request):
  return render(request, 'aged_care.html')


def skilled_nursing_view(request):
  return render(request, 'skilled_nursing.html')


def post_surgery_view(request):
  return render(request, 'post_surgery.html')


def disability_support_view(request):
  return render(request, 'disability_support.html')


def dementia_care_view(request):
  return render(request, 'dementia_care.html')


def hospital_companion_view(request):
  return render(request, 'hospital_companion.html')


def in_home_community_care_view(request):
  return render(request, 'in_home_community_care.html')


def respite_care_view(request):
  return render(request, 'respite_care.html')


def emergency_support_view(request):
  return render(request, 'emergency_support.html')