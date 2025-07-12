import graphene
from user.schema import Mutation as UserMutation


class Query(graphene.ObjectType):
    name = graphene.String(default_value="School Bus API")
    
class Mutation(graphene.ObjectType, UserMutation.Mutation):
    name = graphene.String(default_value="School Bus API")


schema = graphene.Schema(query=Query, mutation=Mutation)