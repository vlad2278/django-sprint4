from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import CommentForm, PostForm, UserEditForm
from .models import Category, Comment, Post, User

POSTS_PER_PAGE = 10


def get_page_obj(request, posts, per_page=POSTS_PER_PAGE):
    return Paginator(posts, per_page).get_page(request.GET.get('page'))


def filter_published_posts(
    posts=Post.objects.all(),
    only_published=True,
    with_comments=True,
):
    posts = posts.select_related('author', 'category', 'location')
    if only_published:
        posts = posts.filter(
            published_date__lte=timezone.now(),
            is_published=True,
            category__is_published=True,
        )
    if with_comments:
        posts = posts.annotate(comment_count=Count('comments')).order_by(
            *Post._meta.ordering
        )
    return posts


def index(request):
    posts = filter_published_posts()
    page_obj = get_page_obj(request, posts)
    return render(
        request,
        'blog/index.html',
        {'page_obj': page_obj},
    )


def post_detail(request, post_id):
    post = get_object_or_404(Post, id=post_id)
    if post.author != request.user:
        post = get_object_or_404(
            filter_published_posts(with_comments=False),
            id=post_id,
        )
    return render(
        request,
        'blog/detail.html',
        {
            'post': post,
            'form': CommentForm(),
            'comments': post.comments.select_related('author'),
        },
    )


def category_posts(request, category_slug):
    category = get_object_or_404(
        Category, slug=category_slug, is_published=True
    )
    posts = filter_published_posts(category.posts)
    page_obj = get_page_obj(request, posts)
    return render(
        request,
        'blog/category.html',
        {
            'category': category,
            'page_obj': page_obj,
        },
    )


def profile(request, username):
    author = get_object_or_404(User, username=username)
    posts = filter_published_posts(
        author.posts, only_published=(request.user != author)
    )
    page_obj = get_page_obj(request, posts)
    return render(
        request,
        'blog/profile.html',
        {
            'profile': author,
            'page_obj': page_obj,
        },
    )


@login_required
def edit_profile(request):
    form = UserEditForm(request.POST or None, instance=request.user)
    if not form.is_valid():
        return render(request, 'blog/user.html', {'form': form})
    form.save()
    return redirect('blog:profile', request.user.username)


@login_required
def create_post(request):
    form = PostForm(request.POST or None, request.FILES or None)
    if not form.is_valid():
        return render(request, 'blog/create.html', {'form': form})
    post = form.save(commit=False)
    post.author = request.user
    post.save()
    return redirect('blog:profile', request.user.username)


@login_required
def edit_post(request, post_id):
    post = get_object_or_404(Post, id=post_id)
    if post.author != request.user:
        return redirect('blog:post_detail', post_id)
    form = PostForm(request.POST or None, request.FILES or None, instance=post)
    if not form.is_valid():
        return render(request, 'blog/create.html', {'form': form})
    post = form.save(commit=False)
    post.author = request.user
    post.save()
    return redirect('blog:post_detail', post_id)


@login_required
def create_comment(request, post_id):
    form = CommentForm(request.POST or None)
    if not form.is_valid():
        return redirect('blog:post_detail', post_id)
    comment = form.save(commit=False)
    comment.author = request.user
    comment.post = get_object_or_404(Post, id=post_id)
    comment.save()
    return redirect('blog:post_detail', post_id)


@login_required
def edit_comment(request, post_id, comment_id):
    comment = get_object_or_404(Comment, id=comment_id)
    if comment.author != request.user:
        return redirect('blog:post_detail', post_id)
    form = CommentForm(request.POST or None, instance=comment)
    if not form.is_valid():
        return render(
            request,
            'blog/comment.html',
            {'form': form, 'comment': comment},
        )
    form.save()
    return redirect('blog:post_detail', post_id)


@login_required()
def delete_post(request, post_id):
    post = get_object_or_404(Post, id=post_id)
    if post.author != request.user:
        return redirect('blog:post_detail', post_id)
    if request.method == 'POST':
        post.delete()
        return redirect('blog:index')
    return render(
        request, 'blog/create.html', {'form': PostForm(instance=post)}
    )


@login_required
def delete_comment(request, post_id, comment_id):
    post = get_object_or_404(Post, id=post_id)
    comment = get_object_or_404(Comment, id=comment_id, post=post)
    if comment.author != request.user:
        return redirect('blog:post_detail', post_id)
    if request.method == 'POST':
        comment.delete()
        return redirect('blog:post_detail', post_id)
    return render(
        request, 'blog/comment.html', {'post': post, 'comment': comment}
    )
