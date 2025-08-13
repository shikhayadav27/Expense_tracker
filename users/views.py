from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from .models import UserProfile
from expenses.models import Expense
from django.core.paginator import Paginator

from .models import UserProfile

from django.shortcuts import render



def home(request):
    return render(request, 'users/home.html')

def signup_view(request):
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']

        #  Check if username already exists
        if User.objects.filter(username=username).exists():
            messages.error(request, 'Username already taken. Try another one.')
            return redirect('signup')

        user = User.objects.create_user(username=username, password=password)
        user.save()
        messages.success(request, 'Account created successfully! You can now login.')
        return redirect('login')

    return render(request, 'users/signup.html')

def login_view(request):
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return redirect('dashboard')
        else:
            messages.error(request, "Invalid credentials")
            return redirect('login')
    return render(request, 'users/login.html')

def logout_view(request):
    logout(request)
    return redirect('home')

#  New Profile View
@login_required
def profile_view(request):
    profile = request.user.userprofile

    if request.method == 'POST':
        if request.FILES.get('profile_image'):
            profile.profile_image = request.FILES['profile_image']
            profile.save()
            messages.success(request, "Profile picture updated.")

    return render(request, 'users/profile.html', {'profile': profile})
