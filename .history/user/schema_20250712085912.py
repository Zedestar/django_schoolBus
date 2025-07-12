from django.contrib.auth import get_user_model
from graphene_django.types import DjangoObjectType
import graphene
from graphene_file_upload.scalars import Upload
User = get_user_model()


# Importing the user model

class UserType(DjangoObjectType):
    class Meta:
        model = User
        fields = ["id", "username", "email", "role", "phone_number", "profile_pic"]

class CreateUser(graphene.Mutation):
    user = graphene.Field(UserType)
    class Arguments:
        username = graphene.String(required=True)
        email = graphene.String(required=True)
        role = graphene.String(required=True)
        phone_number = graphene.String(required=True)
        profile_pic = Upload(required=False)
        password = graphene.String(required=True)
        
        def mutate(self, info, username, email, role, phone_number, profile_pic, password):
            user = User.objects.create_user(
                username=username,
                email=email,
                role=role,
                phone_number=phone_number,
                profile_pic=profile_pic,
                password=password
            )
            return CreateUser(user=user)
        
class Mutation(graphene.ObjectType):
    create_user = CreateUser.Field()