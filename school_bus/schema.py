import graphene
import graphql_jwt
from apps.accounts.schema import Mutation as UserMutation


class Query(graphene.ObjectType):
    name = graphene.String(default_value="School Bus API")
    def resolve_hello(self, info):
        user = info.context.user
        if user.is_authenticated:
            return f"Hello {user.username}"
        return "Hello Anonymous"
    
class Mutation(UserMutation, graphene.ObjectType):
    token_auth = graphql_jwt.ObtainJSONWebToken.Field()
    verify_token = graphql_jwt.Verify.Field()
    refresh_token = graphql_jwt.Refresh.Field()
    name = graphene.String(default_value="School Bus API")


schema = graphene.Schema(query=Query, mutation=Mutation)