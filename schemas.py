from pydantic import BaseModel, ConfigDict, Field


# --- Movies ---
class MovieCreate(BaseModel):
    id: int | None = None
    title: str
    genres: list[str]


class MovieUpdate(BaseModel):
    title: str
    genres: list[str]


class MovieResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    genres: list[str]


# --- Links ---
class LinkCreate(BaseModel):
    movieId: int
    imdbId: str
    tmdbId: int | None = None


class LinkUpdate(BaseModel):
    imdbId: str
    tmdbId: int | None = None


class LinkResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    movieId: int
    imdbId: str
    tmdbId: int | None = None


# --- Ratings ---
class RatingCreate(BaseModel):
    userId: int
    movieId: int
    rating: float = Field(..., ge=0.0, le=5.0)
    timestamp: int


class RatingUpdate(BaseModel):
    userId: int
    movieId: int
    rating: float = Field(..., ge=0.0, le=5.0)
    timestamp: int


class RatingResponse(BaseModel):
    id: int
    userId: int
    movieId: int
    rating: float
    timestamp: int


# --- Tags ---
class TagCreate(BaseModel):
    userId: int
    movieId: int
    tag: str
    timestamp: int


class TagUpdate(BaseModel):
    userId: int
    movieId: int
    tag: str
    timestamp: int


class TagResponse(BaseModel):
    id: int
    userId: int
    movieId: int
    tag: str
    timestamp: int
