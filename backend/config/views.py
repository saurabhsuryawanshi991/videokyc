# backend/views.py
from django.shortcuts import render
from django.views import View
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
import requests
import json
from django.contrib.auth import get_user_model
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth.models import Group

User = get_user_model()

def spa_view(request):
    return render(request, 'index.html')


@method_decorator(csrf_exempt, name='dispatch')
class ExternalAuthView(View):
    """
    Proxy view to validate credentials via external API and handle user creation/login
    """
    
    def post(self, request):
        try:
            # Parse JSON data
            data = json.loads(request.body)
            email = data.get('email')
            password = data.get('password')
            
            print(email, password, "the email and password received in the external auth view")

            if not email or not password:
                return JsonResponse({
                    'error': 'Email and password are required'
                }, status=400)
            
            # Step 1: Validate credentials via external API
            external_api_url = 'https://myuat.crmnextlab.com/restapidlp2/oauth2/token'
            external_response = requests.post(
                external_api_url,
                json={
                    'userName': email,
                    'password': password
                },
                headers={'Content-Type': 'application/json'},
                timeout=30
            )
            
            # If external validation fails, return error
            if external_response.status_code != 200:
                return JsonResponse({
                    'error': 'Invalid credentials'
                }, status=401)
            
            # Try to parse JSON response from external API
            try:
                external_data = external_response.json()
                # Check if the external API indicates success in the response body
                # This is a safety check - adjust based on actual external API response format
                if 'access_token' not in external_data and 'token' not in external_data:
                    # If no token in response, assume failure
                    return JsonResponse({
                        'error': 'Invalid credentials'
                    }, status=401)
            except json.JSONDecodeError:
                # If response is not JSON, assume failure
                return JsonResponse({
                    'error': 'Invalid credentials'
                }, status=401)
            
            # External validation succeeded
            # Step 2: Check if user exists in local database
            try:
                user = User.objects.get(email=email)
                # Check if password is correct for local user (optional)
                # If you want to also validate against local DB password:
                # if not user.check_password(password):
                #     return JsonResponse({'error': 'Invalid credentials'}, status=401)
            except User.DoesNotExist:
                # Step 3: Create user as admin/superuser if doesn't exist
                # Extract first name from email (part before @)
                first_name = email.split('@')[0] if '@' in email else email
                last_name = 'User'
                
                user = User.objects.create_user(
                    email=email,
                    password=password,  # This will be hashed
                    first_name=first_name,
                    last_name=last_name,
                    role='ADMIN',  # Set as admin
                    is_staff=True,
                    is_superuser=True
                )
                
                # Optionally add to admin group if it exists
                try:
                    admin_group = Group.objects.get(name='ADMIN')
                    user.groups.add(admin_group)
                except Group.DoesNotExist:
                    pass  # Group doesn't exist, continue anyway
            
            # Step 4: Generate JWT tokens for the user
            refresh = RefreshToken.for_user(user)
            
            return JsonResponse({
                'success': True,
                'access': str(refresh.access_token),
                'refresh': str(refresh),
                'user': {
                    'id': user.id,
                    'email': user.email,
                    'first_name': user.first_name,
                    'last_name': user.last_name,
                    'role': user.role
                }
            })
            
        except json.JSONDecodeError:
            return JsonResponse({
                'error': 'Invalid JSON data'
            }, status=400)
        except requests.exceptions.RequestException as e:
            return JsonResponse({
                'error': 'External authentication service unavailable'
            }, status=503)
        except Exception as e:
            return JsonResponse({
                'error': 'Internal server error'
            }, status=500)