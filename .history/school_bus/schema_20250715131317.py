import graphene
import graphql_jwt
from user.schema import Mutation as UserMutation


class Query(graphene.ObjectType):
    name = graphene.String(default_value="School Bus API")
    
class Mutation(UserMutation, graphene.ObjectType):
    token_auth = graphql_jwt.ObtainJSONWebToken.Field()
    verify_token = graphql_jwt.Verify.Field()
    refresh_token = graphql_jwt.Refresh.Field()
    name = graphene.String(default_value="School Bus API")


schema = graphene.Schema(query=Query, mutation=Mutation)