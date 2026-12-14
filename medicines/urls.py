from rest_framework.routers import DefaultRouter

from .views import MedicineViewSet, BatchViewSet

router = DefaultRouter()
router.register('medicines', MedicineViewSet)
router.register('batches', BatchViewSet)

urlpatterns = router.urls