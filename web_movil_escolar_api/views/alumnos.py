from django.db import transaction
from django.contrib.auth.models import Group, User
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from django.shortcuts import get_object_or_404

from web_movil_escolar_api.models import Alumnos
from web_movil_escolar_api.serializers import AlumnoSerializer, UserSerializer


class AlumnosAll(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def get(self, request, *args, **kwargs):
        alumnos = Alumnos.objects.filter(user__is_active=True).order_by("id")
        lista = AlumnoSerializer(alumnos, many=True).data
        return Response(lista, status=200)



class AlumnosView(APIView):
    def get_permissions(self):
        if self.request.method in ['GET', 'PUT', 'DELETE']:
            return [permissions.IsAuthenticated()]
        return []  # POST sin autenticación


    def get(self, request, *args, **kwargs):
        alumno_id = request.GET.get("id")
        if not alumno_id:
            total_alumnos = Alumnos.objects.filter(user__is_active=True).count()
            return Response({"alumnos": total_alumnos}, status=200)

        try:
            alumno = Alumnos.objects.get(id=alumno_id, user__is_active=True)
            data = AlumnoSerializer(alumno).data
            return Response(data, status=200)
        except Alumnos.DoesNotExist:
            return Response(
                {"error": "Alumno no encontrado"},
                status=status.HTTP_404_NOT_FOUND
            )


    @transaction.atomic
    def post(self, request, *args, **kwargs):
        user_data = UserSerializer(data=request.data)
        if not user_data.is_valid():
            return Response(user_data.errors, status=status.HTTP_400_BAD_REQUEST)

        email = request.data.get("email")
        password = request.data.get("password")
        role = request.data.get("rol")

        if User.objects.filter(email=email).exists():
            return Response(
                {"message": f"El correo '{email}' ya está registrado."},
                status=status.HTTP_400_BAD_REQUEST
            )

        user = User.objects.create(
            username=email,
            email=email,
            first_name=request.data.get("first_name"),
            last_name=request.data.get("last_name"),
            is_active=True
        )
        user.set_password(password)
        user.save()

        if role:
            group, created = Group.objects.get_or_create(name=role)
            group.user_set.add(user)

        alumno = Alumnos.objects.create(
            user=user,
            matricula=request.data.get("matricula"),
            curp=request.data.get("curp", "").upper(),
            rfc=request.data.get("rfc", "").upper(),
            fecha_nacimiento=request.data.get("fecha_nacimiento"),
            edad=request.data.get("edad"),
            telefono=request.data.get("telefono"),
            ocupacion=request.data.get("ocupacion", "")
        )

        return Response(
            {"message": "Alumno creado correctamente", "alumno_id": alumno.id},
            status=status.HTTP_201_CREATED
        )

    # ACTUALIZAR ALUMNO

    @transaction.atomic
    def put(self, request, *args, **kwargs):
        alumno_id = request.data.get("id")
        if not alumno_id:
            return Response(
                {"error": "El campo 'id' es requerido para actualizar"},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            alumno = Alumnos.objects.get(id=alumno_id, user__is_active=True)
        except Alumnos.DoesNotExist:
            return Response(
                {"error": "Alumno no encontrado"},
                status=status.HTTP_404_NOT_FOUND
            )

        # Actualizar campos del alumno
        alumno.matricula = request.data.get("matricula", alumno.matricula)
        alumno.curp = request.data.get("curp", alumno.curp).upper()
        alumno.rfc = request.data.get("rfc", alumno.rfc).upper()
        alumno.fecha_nacimiento = request.data.get("fecha_nacimiento", alumno.fecha_nacimiento)
        alumno.edad = request.data.get("edad", alumno.edad)
        alumno.telefono = request.data.get("telefono", alumno.telefono)
        alumno.ocupacion = request.data.get("ocupacion", alumno.ocupacion)
        alumno.save()

        # Actualizar usuario
        user = alumno.user
        user.first_name = request.data.get("first_name", user.first_name)
        user.last_name = request.data.get("last_name", user.last_name)
        #no actualizamos email ni contraseña aquí
        user.save()

        return Response(
            {
                "message": "Alumno actualizado correctamente",
                "alumno": AlumnoSerializer(alumno).data
            },
            status=status.HTTP_200_OK
        )

    @transaction.atomic
    def delete(self, request, *args, **kwargs):
        alumno = get_object_or_404(Alumnos, id=request.GET.get("id"))
        try:
            alumno.user.delete()
            return Response({"details":"Alumno eliminado"}, 200)
        except Exception as e:
            return Response({"details":"Algo pasó al eliminar"}, 400)
