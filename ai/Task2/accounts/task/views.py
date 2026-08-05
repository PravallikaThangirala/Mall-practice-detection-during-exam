from django.shortcuts import render,redirect
from django.contrib.auth.models import User
from django.contrib.auth import authenticate,login,logout 
from django.views.decorators.csrf import csrf_exempt
import json
from django.http import JsonResponse
import json
import cv2
import numpy as np
import base64
import io
from PIL import Image
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
import mediapipe as mp
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.contrib.auth import logout

import requests

from django.views.decorators.csrf import csrf_exempt

@csrf_exempt
def save_answersheet(request):
    if request.method == 'POST':
        data = json.loads(request.body)
        request.session['answersheet'] = data.get('answers', [])
        return JsonResponse({'status': 'saved'})
    return JsonResponse({'status': 'invalid'})
def answersheet(request):
    answers = request.session.get('answersheet', [])
    return render(request, 'answersheet.html', {'answers': answers})




def fetch_questions(request):
    response = requests.get('https://opentdb.com/api.php?amount=10&type=multiple')
    data = response.json()
    return JsonResponse({'questions': data['results']})


# Create your views here.
def loginpage(request):
    if request.method == 'POST':
        username = request.POST.get('num1')
        password = request.POST.get('num2')
        user = authenticate(request, username=username, password=password)
        if user is not None:
            # 🚫 BLOCKED USER CHECK
            if hasattr(user, 'profile') and user.profile.is_blocked:
                return render(request, 'login.html', {
                    'result': 'You have been blocked due to malpractice.'
                })

            login(request, user)
            return redirect('home')
        else:
            return render(request, 'login.html', {
                'result': 'Invalid credentials'
            })
    return render(request, 'login.html')


def registerpage(request):
    if request.method=='POST':
        username=request.POST.get('num1')
        password=request.POST.get('num2')
        conpassword=request.POST.get('num3')
        if password!=conpassword:
            return render(request,'register.html',{'result':'Invalid password'})
        user=User.objects.create_user(username=username,password=password)
        return redirect('login')
    return render(request,'register.html')
def home(request):
    return render(request,'home.html')




mp_holistic = mp.solutions.holistic
mp_face_mesh = mp.solutions.face_mesh

@csrf_exempt
def detect_frame(request):
    if request.method != 'POST':
        return JsonResponse({"status": "invalid"})

    try:
        data = json.loads(request.body)
        image_data = data['image'].split(',')[1]
        decoded = base64.b64decode(image_data)
        image = Image.open(io.BytesIO(decoded))
        img_np = np.array(image)
        img = cv2.cvtColor(img_np, cv2.COLOR_RGB2BGR)
    except Exception as e:
        return JsonResponse({"suspicious": True, "message": f"Image decode error: {str(e)}"})

    suspicious = False
    message = ""

    rgb_image = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)

    # Try Holistic first
    with mp_holistic.Holistic(static_image_mode=True, model_complexity=1, min_detection_confidence=0.5) as holistic:
        img.flags.writeable = False
        results = holistic.process(rgb_image)
        img.flags.writeable = True

        if results.pose_landmarks:
            landmarks = results.pose_landmarks.landmark

            nose = landmarks[0]
            left_eye = landmarks[2]
            right_eye = landmarks[5]
            left_shoulder = landmarks[11]
            right_shoulder = landmarks[12]

            # Check if nose is significantly above eyes => head tilted up
            eye_avg_y = (left_eye.y + right_eye.y) / 2
            if nose.y < eye_avg_y - 0.02:
                
                message += "Head tilted up. "
                suspicious = True

            # Check sideways
            shoulder_diff_x = abs(left_shoulder.x - right_shoulder.x)
            nose_center_x = (left_shoulder.x + right_shoulder.x) / 2
            head_shift = abs(nose.x - nose_center_x)

            if head_shift > shoulder_diff_x * 0.3:
                message += "Head turned sideways. "
                suspicious = True
        else:
            # Fallback to FaceMesh if pose landmarks missing
            with mp_face_mesh.FaceMesh(
                static_image_mode=True,
                max_num_faces=1,
                refine_landmarks=True,
                min_detection_confidence=0.5
            ) as face_mesh:
                mesh_results = face_mesh.process(rgb_image)

                if not mesh_results.multi_face_landmarks:
                    return JsonResponse({"suspicious": True, "message": "No face detected"})

                # If face is detected here, assume head is tilted up
                message += "Head tilted up. "
                suspicious = True
    if suspicious:
        print("⚠️ Malpractice detected:", message)
        
    if suspicious and request.user.is_authenticated:
        try:
            request.user.profile.is_blocked = True
            request.user.profile.save()
        except Exception as e:
            print("Profile block failed:", e)

        logout(request)  # logs out user immediately
        return JsonResponse({
            "suspicious": True,
            "message": message or "Malpractice detected!",
            "redirect": True
        })

    return JsonResponse({
        "suspicious": suspicious,
        "message": message or "Normal"
    })
# views.py
@csrf_exempt
def submit_answer(request):
    if request.method == 'POST':
        data = json.loads(request.body)
        question_id = data.get('question')
        selected_answer = data.get('answer')
        print(f"Q{question_id} answered: {selected_answer}")
        return JsonResponse({'status': 'success'})
def score_view(request):
    score = request.GET.get('score', 0)
    total = request.GET.get('total', 0)
    return render(request, 'score.html', {'score': score, 'total': total})



def logout(request):
    return redirect('login')
