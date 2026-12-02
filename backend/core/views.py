import pickle
import numpy as np
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from .forms import CreateUserForm, SkillForm

# # Load the trained model and encoders
# with open('project_suggestion_model.pkl', 'rb') as f:
#     model, skills_mlb, interests_mlb = pickle.load(f)

# # Home Page
# def home(request):
#     return render(request, 'home.html')

# # Signup Page
# from .forms import CreateUserForm

# from django.shortcuts import render, redirect
# from .forms import CreateUserForm
# from django.contrib import messages

# def signupPage(request):
#     if request.method == 'POST':
#         form = CreateUserForm(request.POST)
#         if form.is_valid():
#             form.save()
#             username = form.cleaned_data.get('username')
#             messages.success(request, f'Account created for {username}!')
#             return redirect('login')
#         else:
#             print(form.errors)  # DEBUG: will show why form fails
#     else:
#         form = CreateUserForm()

#     context = {'form': form}
#     return render(request, 'signup.html', context)



# # Login Page
# def loginPage(request):
#     if request.method == 'POST':
#         username = request.POST.get('username')
#         password = request.POST.get('password')

#         user = authenticate(request, username=username, password=password)

#         if user is not None:
#             login(request, user)
#             return redirect('skills')
#         else:
#             return render(request, 'login.html', {'error': 'Invalid Credentials'})

#     return render(request, 'login.html')

# # Skill Form Page
# def skillsPage(request):
#     form = SkillForm()

#     if request.method == 'POST':
#         form = SkillForm(request.POST)
#         if form.is_valid():
#             skills = form.cleaned_data['skills']
#             interests = form.cleaned_data['interests']
#             difficulty = form.cleaned_data['difficulty']

#             # Save them in session for simplicity
#             request.session['skills'] = skills
#             request.session['interests'] = interests
#             request.session['difficulty'] = difficulty

#             return redirect('suggestions')

#     context = {'form': form}
#     return render(request, 'skills.html', context)

# # Suggestions Page
# from django.shortcuts import render, redirect

# import random

# from django.shortcuts import render, redirect

# from django.shortcuts import render, redirect
# import numpy as np

# def suggestionsPage(request):
#     skills = request.session.get('skills')
#     interests = request.session.get('interests')
#     difficulty = request.session.get('difficulty')

#     if not skills or not interests or not difficulty:
#         return redirect('skills')

#     # Encode user inputs
#     user_skills_encoded = skills_mlb.transform([skills])
#     user_interests_encoded = interests_mlb.transform([interests])

#     difficulty_map = {'Easy': 0, 'Medium': 1, 'Hard': 2}
#     difficulty_encoded = np.array([[difficulty_map[difficulty]]])

#     final_input = np.hstack((user_skills_encoded, user_interests_encoded, difficulty_encoded))

#     # Predict Probabilities
#     proba = model.predict_proba(final_input)

#     # Get Top 5 Indices with highest probabilities
#     top_indices = np.argsort(proba[0])[::-1][:5]

#     # Get Project Names from model classes_
#     top_projects = [model.classes_[i] for i in top_indices]

#     context = {
#         'projects': top_projects
#     }
#     return render(request, 'suggestions.html', context)



# from django.contrib.auth import logout

# def logoutPage(request):
#     logout(request)
#     return redirect('home')

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.contrib.auth.models import User
import pickle
import numpy as np
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

import pandas as pd
import joblib
from sklearn.feature_extraction.text import TfidfVectorizer

import os
import pandas as pd
import joblib
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.throttling import UserRateThrottle
import logging
from .recommender import top_titles

logger = logging.getLogger(__name__)

# Get BASE_DIR as root (where manage.py is)
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import joblib
from django.views.generic import TemplateView

class FrontendAppView(TemplateView):
    template_name = 'index.html' 
import os
from rest_framework.views import APIView
from rest_framework.response import Response
from .models import Project
from .serializers import ProjectSerializer
from django.shortcuts import get_object_or_404
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
import json
import openai
from django.conf import settings
from django.views.decorators.csrf import csrf_exempt
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.generics import ListAPIView, RetrieveAPIView
from rest_framework.permissions import IsAuthenticated

# views.py
from django.views.decorators.csrf import ensure_csrf_cookie
from django.http import JsonResponse
from django.middleware.csrf import get_token
@ensure_csrf_cookie
def csrf_token_view(request):
    token = get_token(request)
    return JsonResponse({'csrfToken': token})



# views.py
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods

from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
import json

from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
import json
import openai
from django.conf import settings



import openai
from django.conf import settings
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
import json

from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
import json
import google.generativeai as genai
from django.conf import settings

# Configure Gemini
genai.configure(api_key=settings.GEMINI_API_KEY)

PROMPT_TEMPLATE = """
You are an expert project advisor. A student has selected the project: "{title}" and they have the following skills: {skills}.

Generate the project plan with the following structure:
1. Title
2. Problem Description
3. Proposed Solution
4. System Design (high level)
5. Technology Stack (tools/libraries they can use based on their skills)
6. Working Principle
7. Functional Requirements
8. Workflow (step-by-step how to build)

Be descriptive, clear, explanatory and use bullet points where needed. Keep it practical for a student-level project.
"""


def call_gemini(prompt):
    model = genai.GenerativeModel("gemini-2.0-flash")
    return model.generate_content(prompt).text


class GenerationThrottle(UserRateThrottle):
    scope = 'ai_generation'


MAX_SKILLS = 30
MAX_SKILL_LEN = 50
MAX_TITLE_LEN = 255


@api_view(['POST'])
@permission_classes([IsAuthenticated])
@throttle_classes([GenerationThrottle])
def generate_project_details(request):
    title = request.data.get('title')
    skills = request.data.get('skills', [])
    if not isinstance(title, str) or not title.strip():
        return Response({'error': 'Project title is required'}, status=400)
    title = title.strip()
    if len(title) > MAX_TITLE_LEN:
        return Response({'error': f'title must be at most {MAX_TITLE_LEN} characters'}, status=400)
    if (not isinstance(skills, list) or len(skills) > MAX_SKILLS
            or not all(isinstance(s, str) and len(s) <= MAX_SKILL_LEN for s in skills)):
        return Response(
            {'error': f'skills must be a list of at most {MAX_SKILLS} strings of up to {MAX_SKILL_LEN} characters'},
            status=400,
        )

    try:
        text = call_gemini(PROMPT_TEMPLATE.format(title=title, skills=', '.join(skills)))
    except Exception:
        logger.exception('Gemini generation failed')
        return Response({'error': 'The AI service is temporarily unavailable. Please try again.'}, status=502)

    project = Project.objects.create(
        user=request.user,
        title=title,
        description=text,
        source='gemini',
        input_skills=skills,
    )
    return Response({
        'id': project.id,
        'project_id': project.id,
        'title': project.title,
        'description': project.description,
        'created_at': project.created_at,
    })


class ProjectListView(ListAPIView):
    serializer_class = ProjectSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Project.objects.filter(user=self.request.user)


class ProjectDetailView(RetrieveAPIView):
    serializer_class = ProjectSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Project.objects.filter(user=self.request.user)


class SuggestionAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        skills = request.data.get('skills', [])
        interests = request.data.get('interests', [])
        difficulty = request.data.get('difficulty', 'Medium')
        if not isinstance(skills, list) or not isinstance(interests, list):
            return Response({'error': 'skills and interests must be lists'}, status=400)

        try:
            input_text = ' '.join(map(str, skills + interests + [difficulty]))
            return Response({'projects': top_titles(input_text)})
        except Exception:
            logger.exception('Suggestion failed')
            return Response({'error': 'Failed to generate suggestions'}, status=500)

from django.contrib.auth.models import User
from django.core.mail import send_mail
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

class ResetPasswordView(APIView):
    def post(self, request):
        email = request.data.get('email')
        if not email:
            return Response({'error': 'Email is required'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            user = User.objects.get(email=email)
            # Dummy response — implement your token or real reset link logic
            # In production, you'd use Django's password reset mechanisms
            send_mail(
                subject='Password Reset Request',
                message='Click here to reset your password...',
                from_email='noreply@example.com',
                recipient_list=[email],
                fail_silently=False,
            )
            return Response({'message': 'Reset link sent'}, status=status.HTTP_200_OK)
        except User.DoesNotExist:
            return Response({'error': 'User not found'}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class SignupAPIView(APIView):
    def post(self, request):
        data = request.data
        username = data.get('username')
        email = data.get('email')
        password = data.get('password')

        if User.objects.filter(username=username).exists():
            return Response({'error': 'Username already exists'}, status=status.HTTP_400_BAD_REQUEST)

        user = User.objects.create_user(username=username, email=email, password=password)
        user.save()

        return Response({'message': 'Signup successful'}, status=status.HTTP_201_CREATED)

from rest_framework_simplejwt.views import TokenObtainPairView
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    def validate(self, attrs):
        data = super().validate(attrs)
        data.update({'message': 'Login successful'})
        return data

class CustomTokenView(TokenObtainPairView):
    serializer_class = CustomTokenObtainPairSerializer
