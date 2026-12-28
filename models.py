from sqlalchemy import Column, Float, Integer, String

from database import Base


class MovieModel(Base):
    __tablename__ = "movies"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    title = Column(String, nullable=False)
    genres = Column(String, nullable=False, default="")

    @property
    def genres_list(self) -> list[str]:
        return self.genres.split("|") if self.genres else []


class LinkModel(Base):
    __tablename__ = "links"

    movie_id = Column(Integer, primary_key=True, index=True)
    imdb_id = Column(String, nullable=False)
    tmdb_id = Column(Integer, nullable=True)


class RatingModel(Base):
    __tablename__ = "ratings"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_id = Column(Integer, nullable=False, index=True)
    movie_id = Column(Integer, nullable=False, index=True)
    rating = Column(Float, nullable=False)
    timestamp = Column(Integer, nullable=False)


class TagModel(Base):
    __tablename__ = "tags"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_id = Column(Integer, nullable=False, index=True)
    movie_id = Column(Integer, nullable=False, index=True)
    tag = Column(String, nullable=False)
    timestamp = Column(Integer, nullable=False)
