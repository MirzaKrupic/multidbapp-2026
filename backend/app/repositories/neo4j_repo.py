from neo4j import AsyncDriver


class Neo4jRepository:
    """Neo4j mirrors follow edges for graph traversal and recommendation exercises."""

    def __init__(self, driver: AsyncDriver):
        self.driver = driver

    async def merge_user(self, user_id: int, username: str, display_name: str) -> None:
        async with self.driver.session() as session:
            await session.run(
                """
                MERGE (u:User {id: $id})
                SET u.username = $username, u.display_name = $display_name
                """,
                id=user_id,
                username=username,
                display_name=display_name,
            )

    async def follow(self, follower_id: int, followed_id: int) -> None:
        async with self.driver.session() as session:
            await session.run(
                """
                MATCH (a:User {id: $follower_id}), (b:User {id: $followed_id})
                MERGE (a)-[:FOLLOWS]->(b)
                """,
                follower_id=follower_id,
                followed_id=followed_id,
            )

    async def unfollow(self, follower_id: int, followed_id: int) -> None:
        async with self.driver.session() as session:
            await session.run(
                """
                MATCH (a:User {id: $follower_id})-[r:FOLLOWS]->(b:User {id: $followed_id})
                DELETE r
                """,
                follower_id=follower_id,
                followed_id=followed_id,
            )

    async def people_you_may_know(self, user_id: int, limit: int) -> list[dict]:
        """
        Acceptance criteria:
        - Return friends-of-friends the user does not already follow.
        - Rank by number of shared connections.
        - Exclude the current user from results.
        """
        # TODO(student): Implement friends-of-friends recommendation Cypher query.
        return []

    async def network_post_author_ids(self, user_id: int, limit: int = 10) -> list[int]:
        async with self.driver.session() as session:
            result = await session.run(
                """
                MATCH (:User {id: $user_id})-[:FOLLOWS]->(:User)-[:FOLLOWS]->(candidate:User)
                WHERE candidate.id <> $user_id
                RETURN DISTINCT candidate.id AS id
                LIMIT $limit
                """,
                user_id=user_id,
                limit=limit,
            )
            return [record["id"] async for record in result]
