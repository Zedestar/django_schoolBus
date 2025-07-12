import graphene


class Query(graphene.ObjectType):
    name = graphene.String(default_value="School Bus API")
    
class Mutation(graphene.ObjectType):
    name = graphene.String(default_value="School Bus API")
    pass


schema = graphene.Schema(query=Query, mutation=Mutation)