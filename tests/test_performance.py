"""
Performance tests for Instagram Follower Analyzer.

This module contains performance tests that verify the system behaves correctly
with large follower/following lists and monitors memory usage and processing time.

**Validates: Requirements 2.1, 3.1**
"""

import pytest
import time
import psutil
import os
from typing import List
from datetime import datetime

from instagram_follower_analyzer.processing.data_processor import DataProcessor
from instagram_follower_analyzer.models.user import InstagramUser
from instagram_follower_analyzer.models.analysis import AnalysisResult


class TestPerformance:
    """Performance tests for large datasets."""
    
    def _generate_large_user_list(self, count: int, prefix: str = "user") -> List[InstagramUser]:
        """Generate a large list of mock users for performance testing."""
        users = []
        for i in range(count):
            user = InstagramUser(
                username=f"{prefix}{i}",
                display_name=f"{prefix.title()} {i}",
                user_id=str(1000000 + i),
                profile_url=f"https://instagram.com/{prefix}{i}",
                is_verified=(i % 100 == 0),  # Every 100th user is verified
                is_private=(i % 50 == 0),  # Every 50th user is private
                follower_count=1000 + (i * 10),
                following_count=500 + (i * 5)
            )
            users.append(user)
        return users
    
    def _get_memory_usage_mb(self) -> float:
        """Get current process memory usage in MB."""
        process = psutil.Process(os.getpid())
        return process.memory_info().rss / 1024 / 1024
    
    def test_large_following_list_performance(self):
        """
        Test system performance with large following list (1000 users).
        
        Verifies:
        - Processing completes in reasonable time
        - Memory usage stays within acceptable limits
        - Results are accurate
        
        **Validates: Requirements 2.1**
        """
        # Generate large dataset
        following_count = 1000
        followers_count = 800
        
        following_list = self._generate_large_user_list(following_count, "following")
        # Followers list overlaps with 80% of following list
        followers_list = self._generate_large_user_list(followers_count, "following")
        
        # Measure initial memory
        initial_memory = self._get_memory_usage_mb()
        
        # Process data and measure time
        processor = DataProcessor()
        start_time = time.time()
        
        result = processor.process_analysis(following_list, followers_list, "testuser")
        
        end_time = time.time()
        processing_time = end_time - start_time
        
        # Measure final memory
        final_memory = self._get_memory_usage_mb()
        memory_increase = final_memory - initial_memory
        
        # Verify results
        assert result is not None
        assert len(result.following_list) == following_count
        assert len(result.followers_list) == followers_count
        
        # Expected non-reciprocal: users 800-999 (200 users)
        expected_non_reciprocal = following_count - followers_count
        assert len(result.non_reciprocal_followers) == expected_non_reciprocal
        
        # Performance assertions
        assert processing_time < 5.0, f"Processing took {processing_time:.2f}s, expected < 5s"
        assert memory_increase < 100, f"Memory increased by {memory_increase:.2f}MB, expected < 100MB"
        
        print(f"\nPerformance metrics for {following_count} following, {followers_count} followers:")
        print(f"  Processing time: {processing_time:.3f}s")
        print(f"  Memory increase: {memory_increase:.2f}MB")
        print(f"  Non-reciprocal followers found: {len(result.non_reciprocal_followers)}")
    
    def test_very_large_dataset_performance(self):
        """
        Test system performance with very large dataset (5000 users).
        
        Verifies:
        - System can handle very large lists
        - Processing completes in reasonable time
        - Memory usage is acceptable
        
        **Validates: Requirements 2.1, 3.1**
        """
        # Generate very large dataset
        following_count = 5000
        followers_count = 4000
        
        following_list = self._generate_large_user_list(following_count, "following")
        # Followers list overlaps with 80% of following list
        followers_list = self._generate_large_user_list(followers_count, "following")
        
        # Measure initial memory
        initial_memory = self._get_memory_usage_mb()
        
        # Process data and measure time
        processor = DataProcessor()
        start_time = time.time()
        
        result = processor.process_analysis(following_list, followers_list, "testuser")
        
        end_time = time.time()
        processing_time = end_time - start_time
        
        # Measure final memory
        final_memory = self._get_memory_usage_mb()
        memory_increase = final_memory - initial_memory
        
        # Verify results
        assert result is not None
        assert len(result.following_list) == following_count
        assert len(result.followers_list) == followers_count
        
        # Expected non-reciprocal: users 4000-4999 (1000 users)
        expected_non_reciprocal = following_count - followers_count
        assert len(result.non_reciprocal_followers) == expected_non_reciprocal
        
        # Performance assertions (more lenient for very large dataset)
        assert processing_time < 30.0, f"Processing took {processing_time:.2f}s, expected < 30s"
        assert memory_increase < 500, f"Memory increased by {memory_increase:.2f}MB, expected < 500MB"
        
        print(f"\nPerformance metrics for {following_count} following, {followers_count} followers:")
        print(f"  Processing time: {processing_time:.3f}s")
        print(f"  Memory increase: {memory_increase:.2f}MB")
        print(f"  Non-reciprocal followers found: {len(result.non_reciprocal_followers)}")
    
    def test_processing_time_scales_linearly(self):
        """
        Test that processing time scales approximately linearly with dataset size.
        
        Verifies:
        - Algorithm efficiency
        - No exponential time complexity issues
        
        **Validates: Requirements 2.1, 3.1**
        """
        sizes = [100, 500, 1000, 2000]
        processing_times = []
        
        for size in sizes:
            following_list = self._generate_large_user_list(size, "following")
            followers_list = self._generate_large_user_list(int(size * 0.8), "following")
            
            processor = DataProcessor()
            start_time = time.time()
            
            result = processor.process_analysis(following_list, followers_list, "testuser")
            
            end_time = time.time()
            processing_time = end_time - start_time
            processing_times.append(processing_time)
            
            # Verify correctness
            assert result is not None
            assert len(result.following_list) == size
        
        # Check that processing time increases roughly linearly
        # Time for 2000 should be less than 25x time for 100 (allowing for overhead)
        time_ratio = processing_times[-1] / processing_times[0]
        size_ratio = sizes[-1] / sizes[0]
        
        assert time_ratio < size_ratio * 1.5, (
            f"Processing time ratio ({time_ratio:.2f}) is too high compared to "
            f"size ratio ({size_ratio:.2f}), suggesting non-linear scaling"
        )
        
        print("\nProcessing time scaling:")
        for size, proc_time in zip(sizes, processing_times):
            print(f"  {size} users: {proc_time:.4f}s")
        print(f"  Time ratio (2000/100): {time_ratio:.2f}x")
        print(f"  Size ratio (2000/100): {size_ratio:.2f}x")
    
    def test_memory_efficiency_with_large_dataset(self):
        """
        Test memory efficiency when processing large datasets.
        
        Verifies:
        - Memory usage is reasonable
        - No memory leaks
        - Proper cleanup after processing
        
        **Validates: Requirements 2.1, 3.1**
        """
        # Generate large dataset
        following_count = 3000
        followers_count = 2500
        
        following_list = self._generate_large_user_list(following_count, "following")
        followers_list = self._generate_large_user_list(followers_count, "following")
        
        # Measure memory before processing
        initial_memory = self._get_memory_usage_mb()
        
        # Process data
        processor = DataProcessor()
        result = processor.process_analysis(following_list, followers_list, "testuser")
        
        # Measure memory during processing
        peak_memory = self._get_memory_usage_mb()
        memory_during_processing = peak_memory - initial_memory
        
        # Clear references to allow garbage collection
        del result
        del following_list
        del followers_list
        del processor
        
        # Force garbage collection
        import gc
        gc.collect()
        
        # Measure memory after cleanup
        final_memory = self._get_memory_usage_mb()
        memory_after_cleanup = final_memory - initial_memory
        
        # Verify memory efficiency
        assert memory_during_processing < 300, (
            f"Memory usage during processing ({memory_during_processing:.2f}MB) "
            f"exceeds threshold (300MB)"
        )
        
        # Verify memory is mostly released after cleanup (only if there was significant memory usage)
        if memory_during_processing > 1.0:  # Only check if we used more than 1MB
            assert memory_after_cleanup < memory_during_processing * 0.5, (
                f"Memory not properly released after cleanup: "
                f"{memory_after_cleanup:.2f}MB remaining vs {memory_during_processing:.2f}MB peak"
            )
        
        print(f"\nMemory efficiency metrics:")
        print(f"  Initial memory: {initial_memory:.2f}MB")
        print(f"  Peak memory: {peak_memory:.2f}MB")
        print(f"  Memory during processing: {memory_during_processing:.2f}MB")
        print(f"  Memory after cleanup: {memory_after_cleanup:.2f}MB")
        print(f"  Memory released: {(memory_during_processing - memory_after_cleanup):.2f}MB")
    
    def test_concurrent_processing_performance(self):
        """
        Test performance when processing multiple analyses sequentially.
        
        Verifies:
        - No performance degradation over multiple runs
        - Proper cleanup between runs
        - Consistent processing times
        
        **Validates: Requirements 2.1, 3.1**
        """
        num_runs = 5
        dataset_size = 500
        processing_times = []
        
        for run in range(num_runs):
            following_list = self._generate_large_user_list(dataset_size, f"run{run}_following")
            followers_list = self._generate_large_user_list(int(dataset_size * 0.8), f"run{run}_following")
            
            processor = DataProcessor()
            start_time = time.time()
            
            result = processor.process_analysis(following_list, followers_list, f"testuser{run}")
            
            end_time = time.time()
            processing_time = end_time - start_time
            processing_times.append(processing_time)
            
            # Verify correctness
            assert result is not None
            assert len(result.following_list) == dataset_size
            
            # Clean up
            del result
            del following_list
            del followers_list
            del processor
        
        # Verify consistent performance across runs
        avg_time = sum(processing_times) / len(processing_times)
        max_time = max(processing_times)
        min_time = min(processing_times)
        
        # Max time should not be more than 2.5x min time (allowing for system variance)
        time_variance = max_time / min_time
        assert time_variance < 2.5, (
            f"Processing time variance too high: {time_variance:.2f}x "
            f"(min: {min_time:.4f}s, max: {max_time:.4f}s)"
        )
        
        print(f"\nConcurrent processing metrics ({num_runs} runs, {dataset_size} users each):")
        print(f"  Average time: {avg_time:.4f}s")
        print(f"  Min time: {min_time:.4f}s")
        print(f"  Max time: {max_time:.4f}s")
        print(f"  Time variance: {time_variance:.2f}x")
        print(f"  Individual times: {[f'{t:.4f}s' for t in processing_times]}")
    
    def test_edge_case_all_non_reciprocal(self):
        """
        Test performance when all following users are non-reciprocal.
        
        Verifies:
        - Worst-case scenario performance
        - Correct handling of maximum non-reciprocal count
        
        **Validates: Requirements 2.1, 3.1**
        """
        following_count = 2000
        
        # No overlap between following and followers - use different ID ranges
        following_list = self._generate_large_user_list(following_count, "following")
        # Generate followers with different ID range to ensure no overlap
        followers_list = []
        for i in range(following_count):
            user = InstagramUser(
                username=f"follower{i}",
                display_name=f"Follower {i}",
                user_id=str(2000000 + i),  # Different ID range
                profile_url=f"https://instagram.com/follower{i}",
                is_verified=(i % 100 == 0),
                is_private=(i % 50 == 0),
                follower_count=1000 + (i * 10),
                following_count=500 + (i * 5)
            )
            followers_list.append(user)
        
        # Measure performance
        initial_memory = self._get_memory_usage_mb()
        processor = DataProcessor()
        start_time = time.time()
        
        result = processor.process_analysis(following_list, followers_list, "testuser")
        
        end_time = time.time()
        processing_time = end_time - start_time
        final_memory = self._get_memory_usage_mb()
        memory_increase = final_memory - initial_memory
        
        # Verify all are non-reciprocal
        assert len(result.non_reciprocal_followers) == following_count
        assert result.statistics['non_reciprocal_count'] == following_count
        assert result.statistics['reciprocal_count'] == 0
        
        # Performance should still be acceptable
        assert processing_time < 10.0, f"Processing took {processing_time:.2f}s, expected < 10s"
        assert memory_increase < 200, f"Memory increased by {memory_increase:.2f}MB, expected < 200MB"
        
        print(f"\nEdge case performance (all non-reciprocal, {following_count} users):")
        print(f"  Processing time: {processing_time:.3f}s")
        print(f"  Memory increase: {memory_increase:.2f}MB")
        print(f"  Non-reciprocal followers: {len(result.non_reciprocal_followers)}")
    
    def test_edge_case_all_reciprocal(self):
        """
        Test performance when all following users are reciprocal.
        
        Verifies:
        - Best-case scenario performance
        - Correct handling of zero non-reciprocal count
        
        **Validates: Requirements 2.1, 3.1**
        """
        user_count = 2000
        
        # Complete overlap between following and followers
        following_list = self._generate_large_user_list(user_count, "user")
        followers_list = self._generate_large_user_list(user_count, "user")
        
        # Measure performance
        initial_memory = self._get_memory_usage_mb()
        processor = DataProcessor()
        start_time = time.time()
        
        result = processor.process_analysis(following_list, followers_list, "testuser")
        
        end_time = time.time()
        processing_time = end_time - start_time
        final_memory = self._get_memory_usage_mb()
        memory_increase = final_memory - initial_memory
        
        # Verify all are reciprocal
        assert len(result.non_reciprocal_followers) == 0
        assert result.statistics['non_reciprocal_count'] == 0
        assert result.statistics['reciprocal_count'] == user_count
        
        # Performance should be good (best case)
        assert processing_time < 10.0, f"Processing took {processing_time:.2f}s, expected < 10s"
        assert memory_increase < 200, f"Memory increased by {memory_increase:.2f}MB, expected < 200MB"
        
        print(f"\nEdge case performance (all reciprocal, {user_count} users):")
        print(f"  Processing time: {processing_time:.3f}s")
        print(f"  Memory increase: {memory_increase:.2f}MB")
        print(f"  Non-reciprocal followers: {len(result.non_reciprocal_followers)}")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
