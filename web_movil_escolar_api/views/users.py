from django.db.models import *
from django.db import transaction
from web_movil_escolar_api.serializers import UserSerializer, AdminSerializer, MaestroSerializer
from web_movil_escolar_api.models import Administradores, User, Maestros, Alumnos
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView  # ← Aunque tu profe use CreateAPIView, mejor usa APIView
from django.contrib.auth.models import Group
from django.shortcuts import get_object_or_404
import json
from rest_framework import generics


class AdminAll(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def get(self, request, *args, **kwargs):
        admins = Administradores.objects.filter(user__is_active=1).order_by("id")
        lista = AdminSerializer(admins, many=True).data
        return Response(lista, status=200)


class AdminView(APIView):
    def get_permissions(self):
        if self.request.method in ['GET', 'PUT', 'DELETE']:
            return [permissions.IsAuthenticated()]
        return []  # POST sin token

    def get(self, request, *args, **kwargs):
        admin_id = request.GET.get("id")
        if not admin_id:

            total_admins = Administradores.objects.filter(user__is_active=True).count()
            total_maestros = Maestros.objects.filter(user__is_active=True).count()
            total_alumnos = Alumnos.objects.filter(user__is_active=True).count()
            return Response({
                "admins": total_admins,
                "maestros": total_maestros,
                "alumnos": total_alumnos
            }, status=200)

        # Si SÍ hay ?id=123, devolvemos el admin
        admin = get_object_or_404(Administradores, id=admin_id, user__is_active=True)
        data = AdminSerializer(admin, many=False).data
        return Response(data, status=200)

    @transaction.atomic
    def post(self, request, *args, **kwargs):
        user_serializer = UserSerializer(data=request.data)
        if user_serializer.is_valid():
            role = request.data.get('rol')
            first_name = request.data.get('first_name')
            last_name = request.data.get('last_name')
            email = request.data.get('email')
            password = request.data.get('password')

            if User.objects.filter(email=email).exists():
                return Response({"message": f"Username {email}, is already taken"}, status=400)

            user = User.objects.create(
                username=email,
                email=email,
                first_name=first_name,
                last_name=last_name,
                is_active=1
            )
            user.set_password(password)
            user.save()

            group, created = Group.objects.get_or_create(name=role)
            group.user_set.add(user)

            admin = Administradores.objects.create(
                user=user,
                clave_admin=request.data.get("clave_admin"),
                telefono=request.data.get("telefono"),
                rfc=request.data.get("rfc", "").upper(),
                edad=request.data.get("edad"),
                ocupacion=request.data.get("ocupacion")
            )

            return Response({"admin_created_id": admin.id}, status=201)

        return Response(user_serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @transaction.atomic
    def put(self, request, *args, **kwargs):
        admin = get_object_or_404(Administradores, id=request.data.get("id"))
        # Actualizar campos del admin
        admin.clave_admin = request.data.get("clave_admin", admin.clave_admin)
        admin.telefono = request.data.get("telefono", admin.telefono)
        admin.rfc = request.data.get("rfc", admin.rfc).upper()
        admin.edad = request.data.get("edad", admin.edad)
        admin.ocupacion = request.data.get("ocupacion", admin.ocupacion)
        admin.save()

        # Actualizar usuario
        user = admin.user
        user.first_name = request.data.get("first_name", user.first_name)
        user.last_name = request.data.get("last_name", user.last_name)
        user.save()

        return Response({
            "message": "Administrador actualizado correctamente",
            "admin": AdminSerializer(admin).data
        }, status=200)


    @transaction.atomic
    def delete(self, request, *args, **kwargs):
        admin_id = request.GET.get("id")
        if not admin_id:
            return Response({"error": "ID requerido"}, status=400)

        admin = get_object_or_404(Administradores, id=admin_id)
        try:
            admin.user.delete()
            return Response({"details": "Administrador eliminado"}, status=200)
        except Exception as e:
            return Response({"details": "Algo pasó al eliminar"}, status=400)

class TotalUsers(generics.CreateAPIView):
        #Contar el total de cada tipo de usuarios
    def get(self, request, *args, **kwargs):
        # TOTAL ADMINISTRADORES
        admin_qs = Administradores.objects.filter(user__is_active=True)
        total_admins = admin_qs.count()

        # TOTAL MAESTROS
        maestros_qs = Maestros.objects.filter(user__is_active=True)
        lista_maestros = MaestroSerializer(maestros_qs, many=True).data

        # Convertir materias_json solo si existen maestros
        for maestro in lista_maestros:
            try:
                maestro["materias_json"] = json.loads(maestro["materias_json"])
            except Exception:
                maestro["materias_json"] = []  # fallback seguro

        total_maestros = maestros_qs.count()

        # TOTAL ALUMNOS
        alumnos_qs = Alumnos.objects.filter(user__is_active=True)
        total_alumnos = alumnos_qs.count()

        # Respuesta final SIEMPRE válida
        return Response(
            {
                "admins": total_admins,
                "maestros": total_maestros,
                "alumnos": total_alumnos
            },
            status=200
        )
