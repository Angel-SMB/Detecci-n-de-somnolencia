# -*- coding: utf-8 -*-
"""
Created on Thu Oct 16 22:13:02 2025

@author: angel
"""

from django.shortcuts import render
from django.http import StreamingHttpResponse, JsonResponse
from django.core.cache import cache
import cv2
import mediapipe as mp
import numpy as np
import time

mp_face_mesh = mp.solutions.face_mesh
mp_drawing = mp.solutions.drawing_utils

# Función para calcular la distancia entre dos puntos
def euclidean_distance(a, b):
	return np.linalg.norm(np.array(a) - np.array(b))

# Cálculo del Eye Aspect Ratio (EAR)
def eye_aspect_ratio(eye_points):
	A = euclidean_distance(eye_points[1], eye_points[5])
	B = euclidean_distance(eye_points[2], eye_points[4])
	C = euclidean_distance(eye_points[0], eye_points[3])
	ear = (A + B) / (2.0 * C)
	return ear

# Cálculo del Mouth Aspect Ratio (MAR) - VERSIÓN CORREGIDA
def mouth_aspect_ratio(mouth_points):
	# Distancia vertical (centro de labios internos)
	A = euclidean_distance(mouth_points[0], mouth_points[1])
	# Distancia horizontal (comisuras externas)
	C = euclidean_distance(mouth_points[2], mouth_points[3])
	# Evitar división por cero si la boca no se detecta
	if C == 0:
		return 0
	mar = A / C
	return mar

def stream_frames(session_key):
	cap = cv2.VideoCapture(0)
	cache_key = f"detection_data_{session_key}"
	if not cap.isOpened():
		print("Error: No se pudo abrir la cámara.")
		return

	EAR_THRESHOLD = 0.20   # Ojos cerrados
	MAR_THRESHOLD = 0.6    # Bostezo
	FRAME_SLEEP = 20       # Cuántos frames continuos para activar alerta

	frames_ojos_cerrados = 0
	drowsy = False
	contador_bostezo = 0
	contador_alerta = 0

	bostezando = False
	alerta_activada = False

	# Inicializa MediaPipe FaceMesh
	with mp_face_mesh.FaceMesh(
		max_num_faces=1,
		refine_landmarks=True,
		min_detection_confidence=0.5,
		min_tracking_confidence=0.5
	) as face_mesh:

		while True:
			success, frame = cap.read()
			if not success:
				break

			# Convierte a RGB
			rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
			results = face_mesh.process(rgb_frame)

			if results.multi_face_landmarks:
				for face_landmarks in results.multi_face_landmarks:
					h, w, _ = frame.shape

					# --- OJOS (referencia a los índices del modelo FaceMesh) ---
					# Ojo izquierdo y derecho (ojo derecho visto desde el frente del usuario)
					left_eye_idx = [33, 160, 158, 133, 153, 144]
					right_eye_idx = [362, 385, 387, 263, 373, 380]

					left_eye = [(int(face_landmarks.landmark[i].x * w),
											int(face_landmarks.landmark[i].y * h)) for i in left_eye_idx]
					right_eye = [(int(face_landmarks.landmark[i].x * w),
											 int(face_landmarks.landmark[i].y * h)) for i in right_eye_idx]

					# --- BOCA ---
					mouth_idx = [13, 14, 61, 291]
					mouth = [(int(face_landmarks.landmark[i].x * w),
									 int(face_landmarks.landmark[i].y * h)) for i in mouth_idx]

					# Calcular EAR y MAR
					left_ear = eye_aspect_ratio(left_eye)
					right_ear = eye_aspect_ratio(right_eye)
					ear = (left_ear + right_ear) / 2.0
					mar = mouth_aspect_ratio(mouth)

					# Mostrar métricas
					"""
					cv2.putText(frame, f'EAR: {ear:.2f}', (30, 50),
											cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
					cv2.putText(frame, f'MAR: {mar:.2f}', (30, 80),
											cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
					"""

					# Detección de somnolencia
					if ear < EAR_THRESHOLD:
						frames_ojos_cerrados += 1
					else:
						frames_ojos_cerrados = max(0, frames_ojos_cerrados - 1)
						

						# Lógica de bostezo (boca)
					if mar > MAR_THRESHOLD:
							# Si NO estaba bostezando antes -> NUEVO BOSTEZO
						if not bostezando:
							contador_bostezo += 1
							bostezando = True
					else:
							# Si SÍ estaba bostezando -> EL BOSTEZO TERMINÓ
						if bostezando:
							bostezando = False

					if frames_ojos_cerrados >= FRAME_SLEEP:
						drowsy = True
						if not alerta_activada:
							contador_alerta += 1
							alerta_activada = True
					else:
						drowsy = False
						alerta_activada = False
					"""
					cv2.putText(frame, f'EAR: {ear:.2f}', (30, 50),
											cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
					cv2.putText(frame, f'MAR: {mar:.2f}', (30, 80),
											cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
					cv2.putText(frame, f'Bostezos: {contador_bostezo}', (int(w * 0.6), 50),
											cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
					cv2.putText(frame, f'Alertas: {contador_alerta}', (int(w * 0.6), 80),
											cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
					"""
					data_to_cache = {
						'yawn_count': contador_bostezo,
						'alert_count': contador_alerta,
						'is_drowsy': drowsy,
						'ear': f"{ear:.2f}",
						'mar': f"{mar:.2f}",
						}
					cache.set(cache_key, data_to_cache, timeout=10)

						# Mostrar ALERTA en la página (en el video)
					if drowsy:
						cv2.putText(frame, "SOMNOLENCIA DETECTADA!", (100, 150),
													cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 0, 255), 3)

					# Dibuja los contornos del rostro
					mp_drawing.draw_landmarks(
						frame,
						face_landmarks,
						mp_face_mesh.FACEMESH_CONTOURS,
						mp_drawing.DrawingSpec(color=(0, 255, 255), thickness=1, circle_radius=1),
						mp_drawing.DrawingSpec(color=(255, 0, 255), thickness=1)
					)

			# Codifica el frame para enviar al navegador
			ret, buffer = cv2.imencode('.jpg', frame)
			frame_bytes = buffer.tobytes()
			yield (b'--frame\r\n'
						 b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')

	cap.release()

def index(request):
	return render(request, 'camera_app/index.html')

def video_feed(request):
	if not request.session.session_key:
		request.session.save()
	session_key = request.session.session_key
	return StreamingHttpResponse(
		stream_frames(session_key),
		content_type='multipart/x-mixed-replace; boundary=frame'
	)
def get_data (request):
	session_key = request.session.session_key
	if not session_key:
		return JsonResponse({'error': 'No session'}, status=400)
	cache_key = f"detection_data_{session_key}"
	data = cache.get(cache_key)
	if data:
		return JsonResponse(data)
	else:
		return JsonResponse({
            'yawn_count': 0,
            'alert_count': 0,
            'is_drowsy': False,
            'ear': "0.00",
            'mar': "0.00",
        })