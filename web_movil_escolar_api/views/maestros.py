from django.db.models import *
from django.db import transaction
from web_movil_escolar_api.serializers import UserSerializer, MaestroSerializer
from web_movil_escolar_api.models import Maestros, User
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView  # <-- Mejor que generics.CreateAPIView
from django.contrib.auth.models import Group
from django.shortcuts import get_object_or_404

import json


class MaestrosAll(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def get(self, request, *args, **kwargs):
        maestros = Maestros.objects.filter(user__is_active=1).order_by("id")
        lista = MaestroSerializer(maestros, many=True).data
        for maestro in lista:
            if isinstance(maestro, dict) and "materias_json" in maestro:
                try:
                    maestro["materias_json"] = json.loads(maestro["materias_json"])
                except Exception:
                    maestro["materias_json"] = []
        return Response(lista, status=200)


class MaestrosView(APIView):
    def get_permissions(self):
        if self.request.method in ['GET', 'PUT', 'DELETE']:
            return [permissions.IsAuthenticated()]
        return []  # POST sin autenticación

    # OBTENER MAESTRO POR ?id=
    def get(self, request, *args, **kwargs):
        maestro_id = request.GET.get("id")
        if not maestro_id:
            total_maestros = Maestros.objects.filter(user__is_active=True).count()
            return Response({"maestros": total_maestros}, status=200)

        try:
            maestro = Maestros.objects.get(id=maestro_id, user__is_active=True)
            data = MaestroSerializer(maestro).data
            # Convertir materias_json si es string
            if "materias_json" in data and isinstance(data["materias_json"], str):
                try:
                    data["materias_json"] = json.loads(data["materias_json"])
                except:
                    data["materias_json"] = []
            return Response(data, status=200)
        except Maestros.DoesNotExist:
            return Response(
                {"error": "Maestro no encontrado"},
                status=status.HTTP_404_NOT_FOUND
            )

    # REGISTRAR NUEVO MAESTRO
    @transaction.atomic
    def post(self, request, *args, **kwargs):
        user = UserSerializer(data=request.data)
        if user.is_valid():
            role = request.data['rol']
            first_name = request.data['first_name']
            last_name = request.data['last_name']
            email = request.data['email']
            password = request.data['password']

            existing_user = User.objects.filter(email=email).first()
            if existing_user:
                return Response({"message": "Username " + email + ", is already taken"}, status=400)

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
            user.save()

            # Crear perfil de maestro
            maestro = Maestros.objects.create(
                user=user,
                id_trabajador=request.data["id_trabajador"],
                fecha_nacimiento=request.data["fecha_nacimiento"],
                telefono=request.data["telefono"],
                rfc=request.data["rfc"].upper(),
                cubiculo=request.data["cubiculo"],
                area_investigacion=request.data["area_investigacion"],
                materias_json=json.dumps(request.data["materias_json"])
            )
            return Response({"maestro_created_id": maestro.id}, status=201)

        return Response(user.errors, status=status.HTTP_400_BAD_REQUEST)

    # ACTUALIZAR MAESTRO
    @transaction.atomic
    def put(self, request, *args, **kwargs):
        maestro_id = request.data.get("id")
        if not maestro_id:
            return Response(
                {"error": "El campo 'id' es requerido"},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            maestro = Maestros.objects.get(id=maestro_id, user__is_active=True)
        except Maestros.DoesNotExist:
            return Response(
                {"error": "Maestro no encontrado"},
                status=status.HTTP_404_NOT_FOUND
            )

        # Actualizar campos del maestro
        maestro.id_trabajador = request.data.get("id_trabajador", maestro.id_trabajador)
        maestro.fecha_nacimiento = request.data.get("fecha_nacimiento", maestro.fecha_nacimiento)
        maestro.telefono = request.data.get("telefono", maestro.telefono)
        maestro.rfc = request.data.get("rfc", maestro.rfc).upper()
        maestro.cubiculo = request.data.get("cubiculo", maestro.cubiculo)
        maestro.area_investigacion = request.data.get("area_investigacion", maestro.area_investigacion)

        # Actualizar materias_json
        materias = request.data.get("materias_json", [])
        if isinstance(materias, list):
            maestro.materias_json = json.dumps(materias)
        elif isinstance(materias, str):
            maestro.materias_json = materias

        maestro.save()

        # Actualizar usuario
        user = maestro.user
        user.first_name = request.data.get("first_name", user.first_name)
        user.last_name = request.data.get("last_name", user.last_name)
        user.save()

        return Response(
            {
                "message": "Maestro actualizado correctamente",
                "maestro": MaestroSerializer(maestro).data
            },
            status=200
        )


    @transaction.atomic
    def delete(self, request, *args, **kwargs):
        maestro_id = request.GET.get("id")
        if not maestro_id:
            return Response({"error": "ID requerido"}, status=400)

        maestro = get_object_or_404(Maestros, id=maestro_id)
        try:
            maestro.user.delete()
            return Response({"details": "Maestro eliminado"}, status=200)
        except Exception as e:
            return Response({"details": "Algo pasó al eliminar"}, status=400)
